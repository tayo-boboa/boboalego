"""Build or check the deterministic offline session packs."""

from __future__ import annotations

import argparse
from pathlib import Path

from bioglow.packs import (
    DEFAULT_MINUTES,
    MODES,
    PACKS_DIR,
    SESSION_NUMBERS,
    PackMode,
    build_all_packs,
    load_pack,
    pack_status,
    validate_pack,
)


def _sessions(value: str) -> list[int]:
    if not value:
        return list(SESSION_NUMBERS)
    numbers: list[int] = []
    for part in value.split(","):
        part = part.strip()
        if not part:
            continue
        number = int(part)
        if number not in SESSION_NUMBERS:
            raise SystemExit(f"session out of range: {number}")
        numbers.append(number)
    return numbers


def _modes(value: str) -> list[PackMode]:
    if not value:
        return list(MODES)
    modes: list[PackMode] = []
    for part in value.split(","):
        part = part.strip().lower()
        if not part:
            continue
        if part not in MODES:
            raise SystemExit(f"unknown mode: {part}")
        modes.append(part)
    return modes


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build deterministic session packs for offline use."
    )
    parser.add_argument(
        "--sessions",
        default="",
        help="comma-separated session numbers (default: all 1-10)",
    )
    parser.add_argument(
        "--modes",
        default="",
        help="comma-separated modes: sprout,builder (default: both)",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=PACKS_DIR,
        help="output directory (default: data/packs)",
    )
    parser.add_argument(
        "--minutes",
        type=int,
        default=DEFAULT_MINUTES,
        help="total session minutes (default: 75)",
    )
    parser.add_argument(
        "--include-xl",
        action="store_true",
        help="include optional xl_1024 part images (counts against PIA-11)",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="validate existing packs without writing",
    )
    args = parser.parse_args()

    sessions = _sessions(args.sessions)
    modes = _modes(args.modes)

    if args.check:
        failures: list[str] = []
        for session in sessions:
            for mode in modes:
                pack = load_pack(session, mode, args.out)
                if pack is None:
                    failures.append(f"{session}-{mode}: missing")
                    continue
                errors = validate_pack(pack)
                if errors:
                    failures.append(
                        f"{session}-{mode}: {'; '.join(errors)}"
                    )
        if failures:
            print("\n".join(failures))
            raise SystemExit(1)
        print(f"checked {len(sessions) * len(modes)} packs")
        return

    paths = build_all_packs(
        sessions=sessions,
        modes=modes,
        directory=args.out,
        minutes=args.minutes,
        include_xl=args.include_xl,
    )
    status = pack_status(args.out)
    print(f"wrote {len(paths)} packs to {args.out}")
    print(f"{status['count']}/{status['expected']} packs present")


if __name__ == "__main__":
    main()
