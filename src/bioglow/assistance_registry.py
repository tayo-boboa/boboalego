"""Checked-in assistance harness registry and version identity.

Implements ADR-0018. The registry is the single source of truth for the nine
assistance keys (`harness_id`, `phase`), their routes, their component
manifests, and their content dependencies. Versions are derived, never stored
by hand, and never deleted.
"""

from __future__ import annotations

import ast
import hashlib
import json
from dataclasses import dataclass
from functools import cache, lru_cache
from pathlib import Path
from typing import Literal

REGISTRY_SCHEMA_VERSION = 1
SHORT_VERSION_LENGTH = 12

RegistryKind = Literal["deterministic", "model-assisted", "mixed"]


def canonical_json(value: object) -> str:
    """Return the canonical JSON form used for every version hash."""
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )


def sha256_hex(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def short_version(version: str) -> str:
    """Render a full version as ``sha256:<12 hex>``."""
    digest = version.removeprefix("sha256:")
    return f"sha256:{digest[:SHORT_VERSION_LENGTH]}"


def _module_path(module: str) -> Path:
    relative = module.replace(".", "/") + ".py"
    return Path(__file__).resolve().parent / relative


@cache
def module_digest(module: str) -> str:
    """Hash a Python behavior module by normalized AST (ADR-0018)."""
    path = _module_path(module)
    source = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    tree = ast.parse(source, filename=module)
    normalized = ast.dump(
        tree, annotate_fields=True, include_attributes=False
    ).encode("utf-8")
    return sha256_hex(normalized)


@lru_cache(maxsize=1)
def provider_policy() -> dict[str, object]:
    """The declared free-first provider policy (ADR-0018)."""
    from bioglow.assistant_generator import (
        GEMINI_DEFAULT_MODEL,
        GEMINI_FALLBACK_MODELS,
        GROQ_DEFAULT_MODEL,
        GROQ_FALLBACK_MODELS,
        MAX_TOKENS,
        OPENROUTER_DEFAULT_MODEL,
        OPENROUTER_FALLBACK_MODELS,
        PROVIDER_CHAIN_BUDGET_SECONDS,
        TIMEOUT_SECONDS,
        TOTAL_BUDGET_SECONDS,
    )

    return {
        "order": ["groq", "openrouter", "gemini"],
        "opt_in": ["openai"],
        "models": {
            "groq": [GROQ_DEFAULT_MODEL, *GROQ_FALLBACK_MODELS],
            "openrouter": [
                OPENROUTER_DEFAULT_MODEL,
                *OPENROUTER_FALLBACK_MODELS,
            ],
            "gemini": [GEMINI_DEFAULT_MODEL, *GEMINI_FALLBACK_MODELS],
        },
        "timeouts_seconds": {
            "request": TIMEOUT_SECONDS,
            "total_budget": TOTAL_BUDGET_SECONDS,
            "provider_chain_budget": PROVIDER_CHAIN_BUDGET_SECONDS,
        },
        "max_tokens": MAX_TOKENS,
    }


@dataclass(frozen=True)
class HarnessEntry:
    harness_id: str
    phase: str
    method: str
    route: str
    kind: RegistryKind
    owner: str
    response_policy: dict[str, object]
    content_dependencies: tuple[str, ...]
    component_modules: dict[str, tuple[str, ...]]

    @property
    def key(self) -> str:
        return f"{self.harness_id}:{self.phase}"

    @property
    def informed_by_model(self) -> bool:
        return self.kind in {"model-assisted", "mixed"}

    def manifest(self) -> dict[str, object]:
        components: dict[str, object] = {}
        for name in (
            "prompt",
            "rules",
            "provider_policy",
            "safety",
            "response",
        ):
            if name == "provider_policy":
                components[name] = (
                    provider_policy()
                    if self.informed_by_model
                    else {"mode": "deterministic"}
                )
                continue
            if name == "response":
                components[name] = self.response_policy
                continue
            modules = self.component_modules.get(name, ())
            if not modules:
                components[name] = {"kind": "none"}
                continue
            components[name] = {
                "modules": list(modules),
                "digests": {
                    module: module_digest(module) for module in modules
                },
            }
        return {
            "harness_id": self.harness_id,
            "phase": self.phase,
            "registry_schema_version": REGISTRY_SCHEMA_VERSION,
            "components": components,
            "content_dependencies": list(self.content_dependencies),
        }

    def full_version(self) -> str:
        return "sha256:" + sha256_hex(
            canonical_json(self.manifest()).encode("utf-8")
        )


def _entry(
    harness_id: str,
    phase: str,
    method: str,
    route: str,
    kind: RegistryKind,
    owner: str,
    *,
    prompt: tuple[str, ...] = (),
    rules: tuple[str, ...],
    response: dict[str, object],
    content: tuple[str, ...],
) -> HarnessEntry:
    return HarnessEntry(
        harness_id=harness_id,
        phase=phase,
        method=method,
        route=route,
        kind=kind,
        owner=owner,
        response_policy=response,
        content_dependencies=content,
        component_modules={
            "prompt": prompt,
            "rules": rules,
            "safety": ("assistant_safety",),
        },
    )


_SLIDE_RESPONSE: dict[str, object] = {"body": ["brief", "suggestions", "starter"]}
_BUILD_RESPONSE: dict[str, object] = {"body": ["brief", "suggestions", "starter"]}
_CHAT_RESPONSE: dict[str, object] = {
    "body": [
        "reply",
        "suggestions",
        "hint_level",
        "intent",
        "role",
        "audience",
        "provider",
        "safety",
    ]
}
_ASK_RESPONSE: dict[str, object] = {
    "body": ["reply", "full_reply", "status", "suggestions", "safety"]
}
_RECALL_RESPONSE: dict[str, object] = {"body": ["reply", "full_reply", "status", "suggestions"]}
_GAME_RESPONSE: dict[str, object] = {"body": ["plan", "reply", "next_question"]}


REGISTRY: dict[str, HarnessEntry] = {
    entry.key: entry
    for entry in (
        _entry(
            "slide-helper",
            "starter",
            "GET",
            "/api/sessions/{number}/slides/{slide}/assistance",
            "deterministic",
            "curriculum",
            rules=("curriculum_assistant",),
            response=_SLIDE_RESPONSE,
            content=("curriculum_outline", "session_catalog"),
        ),
        _entry(
            "slide-helper",
            "chat",
            "POST",
            "/api/assistance/curriculum",
            "mixed",
            "curriculum",
            prompt=("assistant_generator",),
            rules=("curriculum_assistant",),
            response=_CHAT_RESPONSE,
            content=("curriculum_outline", "session_catalog"),
        ),
        _entry(
            "build-helper",
            "starter",
            "GET",
            "/api/builds/{build_id}/pages/{page}/assistance",
            "deterministic",
            "curriculum",
            rules=("build_assistant",),
            response=_BUILD_RESPONSE,
            content=("build_corpus", "session_catalog"),
        ),
        _entry(
            "build-helper",
            "chat",
            "POST",
            "/api/assistance/build",
            "mixed",
            "curriculum",
            prompt=("assistant_generator",),
            rules=("build_assistant", "curriculum_assistant"),
            response=_CHAT_RESPONSE,
            content=("build_corpus", "session_catalog"),
        ),
        _entry(
            "ask",
            "answer",
            "POST",
            "/api/voice/ask",
            "deterministic",
            "retrieval",
            rules=("answer_builder", "orchestrator"),
            response=_ASK_RESPONSE,
            content=("answer_bundle", "content_ontology"),
        ),
        _entry(
            "project-recall",
            "answer",
            "POST",
            "/api/voice/ask",
            "deterministic",
            "projects",
            rules=("media.memory",),
            response=_RECALL_RESPONSE,
            content=("project_memory",),
        ),
        _entry(
            "game-lab",
            "describe",
            "POST",
            "/api/game-lab/describe",
            "deterministic",
            "game-lab",
            rules=(
                "build_lab.matching",
                "build_lab.content",
                "build_lab.types",
            ),
            response={"body": ["text", "candidates"]},
            content=("build_lab_inventory", "game_families"),
        ),
        _entry(
            "game-lab",
            "plan",
            "POST",
            "/api/game-lab/plan",
            "deterministic",
            "game-lab",
            rules=(
                "build_lab.game_plan",
                "build_lab.recipe",
                "build_lab.matching",
            ),
            response=_GAME_RESPONSE,
            content=("build_lab_inventory", "game_families"),
        ),
        _entry(
            "game-lab",
            "intent",
            "POST",
            "/api/game-lab/intent",
            "deterministic",
            "game-lab",
            rules=("build_lab.game_plan", "build_lab.content"),
            response={"body": ["queries", "strategy", "include_household"]},
            content=("build_lab_inventory", "game_families"),
        ),
    )
}


def entry_for(harness_id: str, phase: str) -> HarnessEntry:
    try:
        return REGISTRY[f"{harness_id}:{phase}"]
    except KeyError as error:
        raise KeyError(
            f"unknown assistance harness: {harness_id}:{phase}"
        ) from error


@cache
def full_version(harness_id: str, phase: str) -> str:
    return entry_for(harness_id, phase).full_version()


def short_version_for(harness_id: str, phase: str) -> str:
    return short_version(full_version(harness_id, phase))


def identity(harness_id: str, phase: str) -> dict[str, str]:
    return {
        "id": harness_id,
        "phase": phase,
        "version": short_version_for(harness_id, phase),
    }


def assistance_route_keys() -> set[tuple[str, str]]:
    """Every assistance route with its distinct harness phases.

    Ask and project recall share one route but are different keys, so the
    route set is not enough to prove coverage. This returns the key set.
    """
    return {
        (entry.harness_id, entry.phase) for entry in REGISTRY.values()
    }
