"""Extract rows from the First Inspire workbook.

Column A is the row label; a generated header (`section`, `item 1`, ...) is
repeated on every non-empty row, so no source cell is dropped as a header row.
Chunking and token splitting belong to T-005.
"""

from __future__ import annotations

import json
import re
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

DOC_IDS = {
    "First-Inspire Workbook.xlsx": "workbook",
}


def doc_id_for(path: Path) -> str:
    if path.name in DOC_IDS:
        return DOC_IDS[path.name]
    return re.sub(r"[^a-z0-9]+", "-", path.stem.lower()).strip("-")


def _cell_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def _header(width: int) -> list[str]:
    return ["section", *(f"item {index}" for index in range(1, width))]


def extract_xlsx(path: Path, doc_id: str, source_label: str) -> dict[str, Any]:
    workbook = load_workbook(path, read_only=True, data_only=True)
    sheets: list[dict[str, Any]] = []
    try:
        for sheet in workbook.worksheets:
            rows: list[dict[str, Any]] = []
            width = 0
            for row_number, cells in enumerate(sheet.iter_rows(values_only=True), start=1):
                values = [_cell_text(cell) for cell in cells]
                if not any(values):
                    continue
                while values and not values[-1]:
                    values.pop()
                width = max(width, len(values))
                rows.append({"row": row_number, "values": values})
            header = _header(max(width, 1))
            for row in rows:
                row["header"] = header
                row["text"] = " | ".join(
                    f"{header[index]}: {value}"
                    for index, value in enumerate(row["values"])
                    if value
                )
            sheets.append({"sheet": sheet.title, "header": header, "rows": rows})
    finally:
        workbook.close()

    return {
        "doc_id": doc_id,
        "source_path": source_label,
        "sheet_count": len(sheets),
        "extracted_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "sheets": sheets,
    }


def _normalized_records(document: dict[str, Any]) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    sequence = 0
    for sheet in document["sheets"]:
        for row in sheet["rows"]:
            sequence += 1
            records.append(
                {
                    "record_id": f"{document['doc_id']}#r{sequence:03d}",
                    "doc_id": document["doc_id"],
                    "source_path": document["source_path"],
                    "sheet": sheet["sheet"],
                    "row": row["row"],
                    "header": row["header"],
                    "values": row["values"],
                    "text": row["text"],
                }
            )
    return records


def extract_all_xlsx(source_dir: Path, out_dir: Path) -> list[dict[str, Any]]:
    source_dir = source_dir.resolve()
    out_dir = out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    summaries: list[dict[str, Any]] = []
    for path in sorted(source_dir.rglob("*.xlsx")):
        doc_id = doc_id_for(path)
        source_label = path.relative_to(source_dir).as_posix()
        record = extract_xlsx(path, doc_id, source_label)
        destination = out_dir / doc_id / "sheets.json"
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            json.dumps(record, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        records = _normalized_records(record)
        (out_dir / doc_id / "records.jsonl").write_text(
            "".join(
                json.dumps(item, ensure_ascii=False, sort_keys=True) + "\n"
                for item in records
            ),
            encoding="utf-8",
        )
        summaries.append(
            {
                "doc_id": doc_id,
                "sheets": record["sheet_count"],
                "rows": len(records),
                "output": str(destination),
            }
        )
    return summaries
