"""Harness registry and version identity (ADR-0018)."""

from __future__ import annotations

import re

import pytest

from bioglow.assistance_registry import (
    REGISTRY,
    REGISTRY_SCHEMA_VERSION,
    canonical_json,
    entry_for,
    full_version,
    identity,
    module_digest,
    provider_policy,
    short_version,
    short_version_for,
)

EXPECTED_KEYS = {
    "slide-helper:starter",
    "slide-helper:chat",
    "build-helper:starter",
    "build-helper:chat",
    "ask:answer",
    "project-recall:answer",
    "game-lab:describe",
    "game-lab:plan",
    "game-lab:intent",
}


def test_registry_covers_the_nine_keys() -> None:
    assert set(REGISTRY) == EXPECTED_KEYS


def test_registry_entries_name_a_route_and_owner() -> None:
    for entry in REGISTRY.values():
        assert entry.method in {"GET", "POST"}
        assert entry.route.startswith("/api/")
        assert entry.owner
        assert entry.kind in {"deterministic", "model-assisted", "mixed"}


def test_version_is_derived_and_stable() -> None:
    first = full_version("ask", "answer")
    second = full_version("ask", "answer")

    assert first == second
    assert first.startswith("sha256:")
    assert len(first) == len("sha256:") + 64


def test_short_version_is_twelve_hex() -> None:
    short = short_version_for("ask", "answer")

    assert re.fullmatch(r"sha256:[0-9a-f]{12}", short)
    assert short_version(full_version("ask", "answer")) == short


def test_identity_shape_matches_the_response_contract() -> None:
    assert identity("game-lab", "plan") == {
        "id": "game-lab",
        "phase": "plan",
        "version": short_version_for("game-lab", "plan"),
    }


def test_safety_component_is_shared_by_every_key() -> None:
    digests = {
        entry.manifest()["components"]["safety"]["digests"][
            "assistant_safety"
        ]
        for entry in REGISTRY.values()
    }

    assert len(digests) == 1


def test_deterministic_and_model_harnesses_declare_different_policies() -> None:
    deterministic = entry_for("ask", "answer").manifest()["components"]
    assisted = entry_for("slide-helper", "chat").manifest()["components"]

    assert deterministic["provider_policy"] == {"mode": "deterministic"}
    assert assisted["provider_policy"] == provider_policy()


def test_provider_policy_is_free_first() -> None:
    policy = provider_policy()

    assert policy["order"] == ["groq", "openrouter", "gemini"]
    assert policy["opt_in"] == ["openai"]


def test_manifest_is_canonical_json() -> None:
    entry = entry_for("project-recall", "answer")

    assert canonical_json(entry.manifest()) == canonical_json(
        entry.manifest()
    )
    assert " " not in canonical_json(entry.manifest())


def test_registry_schema_version_is_pinned() -> None:
    assert REGISTRY_SCHEMA_VERSION == 1
    for entry in REGISTRY.values():
        assert (
            entry.manifest()["registry_schema_version"]
            == REGISTRY_SCHEMA_VERSION
        )


def test_module_digest_ignores_formatting(monkeypatch: pytest.MonkeyPatch) -> None:
    from bioglow.assistance_registry import _module_path

    original = _module_path("assistant_safety").read_text(encoding="utf-8")
    reformatted = original.replace("\n\n\n", "\n\n")

    monkeypatch.setattr(
        "bioglow.assistance_registry._module_path",
        lambda module: _FakePath(reformatted),
    )
    module_digest.cache_clear()
    try:
        assert module_digest("assistant_safety") == module_digest(
            "assistant_safety"
        )
    finally:
        module_digest.cache_clear()


def test_unknown_key_raises() -> None:
    with pytest.raises(KeyError):
        entry_for("game-lab", "nope")


class _FakePath:
    def __init__(self, source: str) -> None:
        self._source = source

    def read_text(self, encoding: str) -> str:
        assert encoding == "utf-8"
        return self._source
