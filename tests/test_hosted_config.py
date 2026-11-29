"""What the public host (render.yaml) can and cannot be configured to do (T-70, HLD section 12)."""

import re
from pathlib import Path

import pytest

from partner_agents.config import Settings

RENDER = Path(__file__).resolve().parents[1] / "render.yaml"
SECRET_NAME = re.compile(r"(KEY|TOKEN|SECRET|PASSWORD|URI|URL)$")


def render_env() -> dict[str, str | None]:
    """The env vars of render.yaml: the value, or None for ``sync: false`` (dashboard only)."""
    env: dict[str, str | None] = {}
    key: str | None = None
    for line in RENDER.read_text(encoding="utf-8").splitlines():
        if match := re.match(r"\s*- key: (\w+)", line):
            key = match.group(1)
            env[key] = None
        elif key and (match := re.match(r'\s*value: "?([^"#\n]*?)"?\s*(#.*)?$', line)):
            env[key] = match.group(1)
    return env


def test_render_yaml_commits_no_secret_values() -> None:
    env = render_env()
    assert env  # the parser found the variables
    for name, value in env.items():
        if SECRET_NAME.search(name):
            assert value is None, f"{name} must be `sync: false`, not a value in git"


def test_the_hosted_service_runs_in_demo_mode() -> None:
    assert render_env()["DEMO_MODE"] == "true"


@pytest.mark.parametrize(
    "dangerous",
    [
        {"OUTREACH_MODE": "gmail_send", "OUTREACH_ALLOWLIST": "victim@example.com"},
        {"OUTREACH_MODE": "gmail_draft"},
        {"VOICE_PROVIDER": "vapi", "VOICE_ALLOWLIST": "+14155550100"},
    ],
    ids=["gmail_send", "gmail_draft", "vapi"],
)
def test_demo_mode_on_the_hosted_configuration_beats_a_send_or_call_setting(
    dangerous: dict[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """The hosted settings plus a dashboard mistake: it still files to the outbox, mock voice."""
    for name, value in render_env().items():
        if value is not None:
            monkeypatch.setenv(name, value)
    for name, value in dangerous.items():
        monkeypatch.setenv(name, value)
    settings = Settings(_env_file=None)  # type: ignore[call-arg]
    assert settings.demo_mode is True
    assert settings.outreach_mode == "outbox"
    assert settings.voice_provider == "mock"
