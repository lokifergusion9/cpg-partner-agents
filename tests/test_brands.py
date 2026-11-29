"""Brand packs: loading, the pre-flight check, the CLI and a second brand end to end (T-67)."""

import asyncio
from pathlib import Path

import pytest

from partner_agents import cli
from partner_agents.brands import (
    DEFAULT_BRAND_DIR,
    BrandPackError,
    check_pack,
    has_errors,
    load_pack,
)
from partner_agents.calls.personas import load_persona
from partner_agents.calls.simulator import simulate_call
from partner_agents.config import Settings
from partner_agents.demo import SAMPLE_BRAND
from partner_agents.fakes import ScriptedChatModel
from partner_agents.prompts.simulator import SimulatorReply
from partner_agents.storage.repo import InMemoryRepository
from tests.graph.test_call import BOOKING, BOOKING_TEXTS, setup

SHIPPED = sorted(DEFAULT_BRAND_DIR.glob("*.toml"))
EMBER = DEFAULT_BRAND_DIR / "ember_and_oak.toml"
VALID = EMBER.read_text(encoding="utf-8")


def write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "pack.toml"
    path.write_text(text, encoding="utf-8")
    return path


def messages(text: str, tmp_path: Path) -> list[str]:
    return [str(f) for f in check_pack(load_pack(write(tmp_path, text)))]


# --- loading ------------------------------------------------------------------------


def test_the_shipped_packs_are_valid_and_the_first_is_the_demo_brand() -> None:
    assert [p.stem for p in SHIPPED] == ["ember_and_oak", "hearthside_crumbs"]
    for path in SHIPPED:
        assert check_pack(load_pack(path)) == []
    assert load_pack(DEFAULT_BRAND_DIR / "hearthside_crumbs.toml").brand == SAMPLE_BRAND


def test_a_fact_needs_no_source_in_a_pack() -> None:
    brand = load_pack(EMBER).brand
    assert {fact.source for fact in brand.approved_facts} == {"brand_profile"}


def test_a_missing_sender_is_rejected_by_name_without_echoing_values(tmp_path: Path) -> None:
    text = VALID.replace('sender_email = "tomas@ember-and-oak.example"\n', "")
    with pytest.raises(BrandPackError, match=r"brand\.sender_email: Field required"):
        load_pack(write(tmp_path, text))
    bad = VALID.replace("tomas@ember-and-oak.example", "not-an-email-at-all")
    with pytest.raises(BrandPackError) as error:
        load_pack(write(tmp_path, bad))
    assert "not-an-email-at-all" not in str(error.value)


def test_a_missing_or_broken_file_is_an_error(tmp_path: Path) -> None:
    with pytest.raises(BrandPackError, match="no brand pack"):
        load_pack(tmp_path / "ghost.toml")
    with pytest.raises(BrandPackError, match="not valid TOML"):
        load_pack(write(tmp_path, "brand = ["))


# --- the pre-flight check -----------------------------------------------------------


def test_a_fact_with_a_number_nobody_approved_is_an_error(tmp_path: Path) -> None:
    text = VALID.replace("keeps for 18 months", "keeps for 24 months")
    found = messages(text, tmp_path)
    assert found == ["error: fact F-3 has the number 24, which is not in approved_numbers"]


def test_a_number_in_the_value_prop_needs_approval_too(tmp_path: Path) -> None:
    text = VALID.replace("small-batch smoked", "number 1 small-batch smoked", 1)
    assert messages(text, tmp_path) == [
        "error: value_prop has the number 1, which is not in approved_numbers"
    ]


def test_too_few_facts_for_the_pitch_is_an_error(tmp_path: Path) -> None:
    head = VALID.split("[[brand.approved_facts]]")[0]
    one_fact = head + '[[brand.approved_facts]]\nid = "F-1"\ntext = "Made in small batches."\n'
    found = messages(one_fact, tmp_path)
    assert any("the pack has 1: add approved facts" in m for m in found)


def test_a_repeated_fact_id_and_an_unknown_timezone_are_errors(tmp_path: Path) -> None:
    text = VALID.replace('id = "F-2"', 'id = "F-1"').replace("America/Chicago", "Mars/Olympus")
    found = messages(text, tmp_path)
    assert "error: fact id F-1 is used more than once" in found
    assert any("timezone 'Mars/Olympus' is not an IANA name" in m for m in found)


def test_an_unknown_playbook_is_an_error(tmp_path: Path) -> None:
    found = messages(VALID.replace('"partner_intro"', '"ghost_playbook"'), tmp_path)
    assert len(found) == 1 and found[0].startswith("error: playbook 'ghost_playbook'")


def test_thin_packs_get_warnings_not_errors(tmp_path: Path) -> None:
    text = VALID.replace(
        'target_regions = ["Texas", "Oklahoma", "Louisiana"]', "target_regions = []"
    )
    text = text.replace('tags = ["role", "founder"]', 'tags = ["founder"]')
    found = check_pack(load_pack(write(tmp_path, text)))
    assert [f.level for f in found] == ["warning", "warning"]
    assert not has_errors(found)
    assert "target_regions is empty" in found[0].message
    assert "no fact is tagged 'role'" in found[1].message


# --- the CLI ------------------------------------------------------------------------


def run_cli(*argv: str) -> tuple[str, int]:
    args = cli.build_parser().parse_args(["brand", "load", *argv])
    return asyncio.run(cli._brand_load(args, Settings(_env_file=None)))


def test_check_lists_findings_and_never_saves(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = InMemoryRepository()
    monkeypatch.setattr(cli, "build_repository", lambda _settings: repo)
    text, code = run_cli(str(EMBER), "--user", "u_9", "--check")
    assert code == 0 and "Ember & Oak: the pack is valid." in text
    assert asyncio.run(repo.get_profile("u_9")) is None


def test_load_saves_the_profile_for_the_user(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = InMemoryRepository()
    monkeypatch.setattr(cli, "build_repository", lambda _settings: repo)
    text, code = run_cli(str(EMBER), "--user", "u_9")
    assert code == 0 and "profile saved for user u_9 in memory only" in text
    saved = asyncio.run(repo.get_profile("u_9"))
    assert saved is not None and saved.brand_name == "Ember & Oak"


def test_a_pack_with_errors_is_not_loaded(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo = InMemoryRepository()
    monkeypatch.setattr(cli, "build_repository", lambda _settings: repo)
    bad = write(tmp_path, VALID.replace("keeps for 18 months", "keeps for 24 months"))
    text, code = run_cli(str(bad), "--user", "u_9")
    assert code == 1 and "not loaded" in text and "number 24" in text
    assert asyncio.run(repo.get_profile("u_9")) is None
    text, code = run_cli(str(tmp_path / "ghost.toml"), "--user", "u_9")
    assert code == 1 and "no brand pack" in text


# --- a second brand, no code change -------------------------------------------------


def test_a_simulated_call_runs_on_the_second_pack_with_its_own_brand() -> None:
    texas = [
        s.model_copy(update={"slot_values": {**s.slot_values, "territory": "Texas"}})
        if s.slot_values
        else s
        for s in BOOKING
    ]
    brand = load_pack(EMBER).brand
    deps, graph, call_id = setup(texas)
    asyncio.run(deps.repo.save_profile("u_1", brand))  # replaces the sample brand
    persona = load_persona("interested_broker")
    simulator = ScriptedChatModel.scripted(*(SimulatorReply(text=t) for t in BOOKING_TEXTS))
    record = asyncio.run(
        simulate_call(graph, deps, simulator, persona, user_id="u_1", call_id=call_id)
    )
    assert record.progress.outcome == "meeting_booked"
    assert record.followup_draft_id is not None
    draft = asyncio.run(deps.repo.get_draft("u_1", record.followup_draft_id))
    assert draft is not None
    assert "Ember & Oak" in draft.body and "Hearthside" not in draft.body
    assert "America/Chicago" in draft.body
    # the closing fallback is the sample's line with this brand's name and sign-off
    agent = " ".join(t.text for t in record.turns if t.speaker == "agent")
    assert "Hearthside" not in agent
