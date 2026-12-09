"""Shared Anthropic client factory supporting direct API keys and Azure AI Foundry OIDC.

Precedence for credentials:
  1. Explicit ``api_key`` argument (when passed by a caller)
  2. ``FOUNDRY_BEARER_TOKEN`` (short-lived Entra Bearer token for Azure AI Foundry OIDC)
  3. ``CB_ANTHROPIC_API_KEY`` (subscription-billed key)
  4. ``ANTHROPIC_API_KEY`` (direct Anthropic API key)

When ``ANTHROPIC_BASE_URL`` is set, it is validated against
``https://*.services.ai.azure.com/anthropic`` and ``ANTHROPIC_API_KEY`` is temporarily
removed from ``os.environ`` while instantiating ``anthropic.Anthropic(auth_token=..., base_url=...)``
so ``anthropic==0.49.0`` does not attach an ``X-Api-Key`` header (which Foundry with
``local_auth_enabled=false`` rejects with HTTP 401).
"""

from __future__ import annotations

import os
import anthropic


def resolve_anthropic_credential(api_key: str | None = None) -> str:
    """Return the first configured Anthropic / Foundry credential, or empty string."""
    return (
        api_key
        or os.environ.get("FOUNDRY_BEARER_TOKEN")
        or os.environ.get("CB_ANTHROPIC_API_KEY")
        or os.environ.get("ANTHROPIC_API_KEY")
        or ""
    )


def build_anthropic_client(api_key: str) -> anthropic.Anthropic:
    """Instantiate an Anthropic client for direct API or Azure AI Foundry OIDC."""
    base_url = os.environ.get("ANTHROPIC_BASE_URL", "").strip().rstrip("/")
    if base_url:
        if not (
            base_url.startswith("https://")
            and base_url.endswith(".services.ai.azure.com/anthropic")
        ):
            raise ValueError(f"Unsupported ANTHROPIC_BASE_URL: {base_url!r}")
        saved_key = os.environ.pop("ANTHROPIC_API_KEY", None)
        try:
            return anthropic.Anthropic(auth_token=api_key, base_url=base_url)
        finally:
            if saved_key is not None:
                os.environ["ANTHROPIC_API_KEY"] = saved_key
    return anthropic.Anthropic(api_key=api_key)
