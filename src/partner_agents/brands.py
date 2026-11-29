"""Brand packs: one TOML file per customer brand (HLD §6.12, T-67).

A pack holds the ``BrandProfile`` (with its approved facts), the numbers the brand has signed
off, and an optional playbook name. ``check_pack`` lists what is wrong or missing before anything
runs; ``load_pack`` refuses a file that does not validate. Pure: nothing here touches the network
or a store (``cli brand load`` saves the profile).

The point of ``approved_numbers`` is rule C-NUM (HLD §6.11): the call agent may say a number only
if a fact, the partner or the proposed time gave it. A figure that appears in a fact, the value
proposition or the sign-off but that the brand never listed is a mistake to catch here, not on a
call.
"""

import tomllib
from pathlib import Path
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ValidationError

from partner_agents.calls.checks import numbers_in
from partner_agents.calls.playbook import PlaybookError, load_playbook
from partner_agents.calls.stages import MIN_PITCH_FACTS
from partner_agents.schemas import BrandProfile

DEFAULT_BRAND_DIR = Path(__file__).resolve().parents[2] / "data" / "brands"
DEFAULT_PLAYBOOK = "partner_intro"
_PROFILE_TEXT = ("brand_name", "product", "value_prop", "category", "sign_off")


class BrandPackError(ValueError):
    """The pack file is missing, is not valid TOML or does not validate."""


class BrandPack(BaseModel):
    brand: BrandProfile
    playbook: str | None = None  # a file in data/playbooks; None means CALL_PLAYBOOK decides
    approved_numbers: list[str] = []  # every figure the brand allows in its facts and texts


class Finding(BaseModel):
    level: Literal["error", "warning"]
    message: str

    def __str__(self) -> str:
        return f"{self.level}: {self.message}"


def load_pack(path: Path) -> BrandPack:
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise BrandPackError(f"no brand pack at {path}") from exc
    except tomllib.TOMLDecodeError as exc:
        raise BrandPackError(f"{path.name} is not valid TOML: {exc}") from exc
    brand = data.get("brand")
    if isinstance(brand, dict):  # a pack writes facts without the source the schema asks for
        for fact in brand.get("approved_facts") or []:
            if isinstance(fact, dict):
                fact.setdefault("source", "brand_profile")
    try:
        return BrandPack.model_validate(data)
    except ValidationError as exc:
        # Field and message only: the input value is never echoed (CLAUDE.md rule 5).
        lines = [f"{'.'.join(str(p) for p in e['loc'])}: {e['msg']}" for e in exc.errors()]
        raise BrandPackError("invalid brand pack:\n  " + "\n  ".join(lines)) from exc


def check_pack(pack: BrandPack, default_playbook: str = DEFAULT_PLAYBOOK) -> list[Finding]:
    """Everything wrong (errors) or thin (warnings) in a pack that validated.

    ``default_playbook`` is the playbook used when the pack names none (``CALL_PLAYBOOK``)."""
    brand = pack.brand
    out: list[Finding] = []

    def error(message: str) -> None:
        out.append(Finding(level="error", message=message))

    def warn(message: str) -> None:
        out.append(Finding(level="warning", message=message))

    try:
        ZoneInfo(brand.timezone)  # calls.scheduler.zone() falls back to UTC; a pack must not
    except (ZoneInfoNotFoundError, ValueError):
        error(f"timezone {brand.timezone!r} is not an IANA name such as America/Chicago")
    ids = [fact.id for fact in brand.approved_facts]
    for fact_id in sorted({i for i in ids if ids.count(i) > 1}):
        error(f"fact id {fact_id} is used more than once")
    if len(ids) < MIN_PITCH_FACTS:
        error(
            f"the pitch stage uses {MIN_PITCH_FACTS} to 3 facts and the pack has {len(ids)}: "
            "add approved facts"
        )
    allowed = numbers_in(" ".join(pack.approved_numbers))
    for fact in brand.approved_facts:
        for number in sorted(numbers_in(fact.text) - allowed):
            error(f"fact {fact.id} has the number {number}, which is not in approved_numbers")
    for name in _PROFILE_TEXT:
        for number in sorted(numbers_in(str(getattr(brand, name))) - allowed):
            error(f"{name} has the number {number}, which is not in approved_numbers")
    if not brand.target_regions:
        warn("target_regions is empty: every territory will count as a fit")
    try:
        playbook = load_playbook(pack.playbook or default_playbook)
    except PlaybookError as exc:
        error(f"playbook {pack.playbook or default_playbook!r}: {exc}")
        return out
    tagged = {tag.lower() for fact in brand.approved_facts for tag in fact.tags}
    for slot in next(s for s in playbook.stages if s.name == "qualification").slots:
        if slot not in tagged:
            warn(f"no fact is tagged {slot!r}: the pitch for a partner who shares it is generic")
    return out


def has_errors(findings: list[Finding]) -> bool:
    return any(f.level == "error" for f in findings)
