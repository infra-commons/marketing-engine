"""Unit tests for pipeline.anthropic_client."""

import os
import pytest

from pipeline.anthropic_client import build_anthropic_client, resolve_anthropic_credential


def test_resolve_precedence(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "direct")
    monkeypatch.setenv("CB_ANTHROPIC_API_KEY", "cb")
    monkeypatch.setenv("FOUNDRY_BEARER_TOKEN", "foundry")
    assert resolve_anthropic_credential("explicit") == "explicit"
    assert resolve_anthropic_credential() == "foundry"
    monkeypatch.delenv("FOUNDRY_BEARER_TOKEN")
    assert resolve_anthropic_credential() == "cb"
    monkeypatch.delenv("CB_ANTHROPIC_API_KEY")
    assert resolve_anthropic_credential() == "direct"
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    assert resolve_anthropic_credential() == ""


def test_build_direct_client(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_BASE_URL", raising=False)
    captured = {}

    def fake_anthropic(**kw):
        captured.update(kw)
        return "client"

    monkeypatch.setattr("anthropic.Anthropic", fake_anthropic)
    assert build_anthropic_client("sk-test") == "client"
    assert captured == {"api_key": "sk-test"}


def test_build_foundry_client_hides_api_key_env(monkeypatch):
    monkeypatch.setenv(
        "ANTHROPIC_BASE_URL",
        "https://rolliq-foundry-claude.services.ai.azure.com/anthropic/",
    )
    monkeypatch.setenv("ANTHROPIC_API_KEY", "should-be-hidden")
    captured = {}

    def fake_anthropic(**kw):
        captured["kwargs"] = kw
        captured["env_during_init"] = os.environ.get("ANTHROPIC_API_KEY")
        return "foundry-client"

    monkeypatch.setattr("anthropic.Anthropic", fake_anthropic)
    assert build_anthropic_client("jwt-token") == "foundry-client"
    assert captured["kwargs"] == {
        "auth_token": "jwt-token",
        "base_url": "https://rolliq-foundry-claude.services.ai.azure.com/anthropic",
    }
    assert captured["env_during_init"] is None
    assert os.environ.get("ANTHROPIC_API_KEY") == "should-be-hidden"


def test_build_foundry_rejects_untrusted_base_url(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_BASE_URL", "https://evil.example.com/anthropic")
    with pytest.raises(ValueError, match="Unsupported ANTHROPIC_BASE_URL"):
        build_anthropic_client("jwt-token")
