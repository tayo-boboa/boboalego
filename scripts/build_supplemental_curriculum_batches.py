from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(ROOT / "src"))

from bioglow.coach_archive_annotations import (  # noqa: E402
    load_semantic_units,
)
from bioglow.complementary_annotations import (  # noqa: E402
    load_complementary_annotations,
)
from bioglow.complementary_coverage import (  # noqa: E402
    load_complementary_coverage,
)
from bioglow.curriculum_registry_references import (  # noqa: E402
    attach_complementary_registry_reference,
    build_complementary_registry_reference,
)
from bioglow.session5_complementary import (  # noqa: E402
    build_session5_complementary_pilot,
)
from bioglow.source_register import load_source_register  # noqa: E402

REGISTER = (
    ROOT / "data" / "ontology" / "complementary-learning-source-register.json"
)
SEMANTIC_UNITS = (
    ROOT / "data" / "ontology" / "complementary-semantic-units.json"
)
PAGE_ANNOTATIONS = (
    ROOT / "data" / "ontology" / "complementary-page-annotations.json"
)
COVERAGE = ROOT / "data" / "ontology" / "complementary-coverage.json"
SESSION_5 = ROOT / "data" / "ontology" / "session-5.json"

BUILDERS = (
    (
        "build_intro_sessions_1_3_ontology.py",
        "intro-sessions-1-3-v1.3.json",
    ),
    (
        "build_sessions_4_6_7_ontology.py",
        "sessions-4-6-7-v1.3.json",
    ),
    (
        "build_sessions_8_10_ontology.py",
        "sessions-8-10-v1.3.json",
    ),
)


def _load_builder(path: Path, module_name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load batch builder {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def build_supplemental_curriculum_batches() -> dict[str, dict[str, Any]]:
    """Build four additive 1.3 batches with one shared registry reference."""
    register = load_source_register(REGISTER)
    semantic_units = load_semantic_units(SEMANTIC_UNITS, register)
    annotations = load_complementary_annotations(PAGE_ANNOTATIONS, register)
    coverage = load_complementary_coverage(
        COVERAGE, register, semantic_units
    )
    reference = build_complementary_registry_reference(
        register, semantic_units, annotations, coverage
    )

    batches: dict[str, dict[str, Any]] = {}
    for index, (filename, output_name) in enumerate(BUILDERS, start=1):
        module = _load_builder(
            SCRIPTS / filename, f"_supplemental_curriculum_batch_{index}"
        )
        base = module.build()
        batches[output_name] = attach_complementary_registry_reference(
            base, reference
        )

    session5 = json.loads(SESSION_5.read_text(encoding="utf-8"))
    session5_pilot = build_session5_complementary_pilot(
        session5, register, semantic_units, annotations
    )
    batches["session-5-complementary.json"] = (
        attach_complementary_registry_reference(session5_pilot, reference)
    )
    return batches


def write_supplemental_curriculum_batches(
    batches: dict[str, dict[str, Any]],
    output_dir: Path,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    for filename, payload in sorted(batches.items()):
        (output_dir / filename).write_text(
            json.dumps(
                payload,
                indent=2,
                sort_keys=True,
                ensure_ascii=False,
            )
            + "\n",
            encoding="utf-8",
        )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT / "data" / "ontology",
        help="Directory for additive 1.3 batch artifacts",
    )
    args = parser.parse_args()
    batches = build_supplemental_curriculum_batches()
    write_supplemental_curriculum_batches(batches, args.output_dir)
    print(
        f"wrote {len(batches)} additive batches to "
        f"{args.output_dir.resolve()}"
    )


if __name__ == "__main__":
    main()
