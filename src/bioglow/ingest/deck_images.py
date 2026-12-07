"""Extract slide-deck images, including SVG, EMF, and WDP, locally.

Raster images are copied. SVG is rendered with Edge headless through an HTML
wrapper. EMF is rendered with Windows GDI+. WDP uses the raster counterpart on
the same slide when one exists; otherwise Windows WIC decodes it. Every output
is recorded with its source deck, slides, hashes, renderer, and status.
"""

from __future__ import annotations

import hashlib
import re
import subprocess
import tempfile
import zipfile
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

SCHEMA_VERSION = "1.0"
RASTER_EXTENSIONS = frozenset({".png", ".jpg", ".jpeg", ".gif"})
VECTOR_EXTENSIONS = frozenset({".svg", ".emf", ".wmf"})
HD_EXTENSIONS = frozenset({".wdp"})

DOC_ID_PATTERN = re.compile(r"session-slides-(\d+|intro)\.pptx$", re.IGNORECASE)
MEDIA_PATTERN = re.compile(r"ppt/media/(.+)$")


def deck_id_for(path: Path) -> str:
    match = DOC_ID_PATTERN.search(path.name)
    if match:
        return f"slides-{match.group(1).lower()}"
    return re.sub(r"[^a-z0-9]+", "-", path.stem.lower()).strip("-")


@dataclass(frozen=True)
class MediaPlan:
    deck_id: str
    media_name: str
    extension: str
    sha256: str
    size: int
    slides: tuple[int, ...]
    role: str
    strategy: str
    output_name: str
    fallback_media: str | None = None


@dataclass
class MediaResult:
    media_name: str
    extension: str
    sha256: str
    size: int
    slides: tuple[int, ...]
    role: str
    strategy: str
    output_name: str | None
    renderer: str
    status: str
    output_sha256: str | None = None
    fallback_media: str | None = None
    error: str | None = None


@dataclass
class DeckResult:
    deck_id: str
    source_path: str
    source_sha256: str
    media: list[MediaResult] = field(default_factory=list)

    @property
    def summary(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for item in self.media:
            counts[item.status] = counts.get(item.status, 0) + 1
        return counts


def _media_names(zf: zipfile.ZipFile) -> list[str]:
    return sorted(name for name in zf.namelist() if MEDIA_PATTERN.match(name))


def _targets(rels_xml: str) -> list[str]:
    targets: list[str] = []
    for relationship in re.findall(r"<Relationship[^>]*>", rels_xml):
        if 'Target="' not in relationship:
            continue
        target = re.search(r'Target="([^"]+)"', relationship)
        if target is None:
            continue
        value = target.group(1)
        if "media/" not in value:
            continue
        # Resolve relative to ppt/slides or ppt/slideLayouts.
        name = value.split("media/", 1)[-1]
        targets.append(f"ppt/media/{name}")
    return targets


def _slide_map(zf: zipfile.ZipFile) -> dict[str, set[int]]:
    mapping: dict[str, set[int]] = {}
    for name in zf.namelist():
        match = re.match(r"ppt/slides/_rels/slide(\d+)\.xml\.rels$", name)
        if not match:
            continue
        slide = int(match.group(1))
        for target in _targets(zf.read(name).decode("utf-8", "ignore")):
            mapping.setdefault(target, set()).add(slide)
    return mapping


def _layout_media(zf: zipfile.ZipFile) -> set[str]:
    media: set[str] = set()
    for name in zf.namelist():
        if not re.match(r"ppt/slideLayouts/_rels/.*\.xml\.rels$", name):
            continue
        media.update(_targets(zf.read(name).decode("utf-8", "ignore")))
    return media


def plan_deck_images(path: Path) -> list[MediaPlan]:
    path = Path(path)
    deck_id = deck_id_for(path)
    with zipfile.ZipFile(path) as zf:
        slide_map = _slide_map(zf)
        layout_media = _layout_media(zf)
        media = []
        for name in _media_names(zf):
            info = zf.getinfo(name)
            data = zf.read(name)
            media.append(
                (
                    name,
                    data,
                    hashlib.sha256(data).hexdigest(),
                    info.file_size,
                )
            )
        raster_by_slide: dict[int, list[tuple[str, int]]] = {}
        for name, _data, _sha, size in media:
            extension = Path(name).suffix.lower()
            if extension not in RASTER_EXTENSIONS:
                continue
            for slide in slide_map.get(name, set()):
                raster_by_slide.setdefault(slide, []).append((name, size))

        plans: list[MediaPlan] = []
        for name, _data, sha, size in media:
            extension = Path(name).suffix.lower()
            slides = tuple(sorted(slide_map.get(name, set())))
            role = "content" if slides else "layout_branding"
            if role == "layout_branding" and name not in layout_media:
                role = "content"
            fallback = None
            if extension in RASTER_EXTENSIONS:
                strategy = "copy"
                output_name = f"{deck_id}__{Path(name).name}"
            elif extension == ".svg":
                strategy = "render_svg"
                output_name = f"{deck_id}__{Path(name).stem}.png"
            elif extension in {".emf", ".wmf"}:
                strategy = "render_emf"
                output_name = f"{deck_id}__{Path(name).stem}.png"
            elif extension in HD_EXTENSIONS:
                candidates = [
                    (candidate_name, candidate_size)
                    for slide in slides
                    for candidate_name, candidate_size in raster_by_slide.get(slide, [])
                ]
                if candidates:
                    fallback = max(candidates, key=lambda item: (item[1], item[0]))[0]
                    strategy = "wdp_raster_fallback"
                    output_name = f"{deck_id}__{Path(fallback).name}"
                else:
                    strategy = "render_wic"
                    output_name = f"{deck_id}__{Path(name).stem}.png"
            else:
                strategy = "copy"
                output_name = f"{deck_id}__{Path(name).name}"
            plans.append(
                MediaPlan(
                    deck_id=deck_id,
                    media_name=name,
                    extension=extension,
                    sha256=sha,
                    size=size,
                    slides=slides,
                    role=role,
                    strategy=strategy,
                    output_name=output_name,
                    fallback_media=fallback,
                )
            )
    return sorted(plans, key=lambda plan: plan.media_name)


def _write_png_placeholder(path: Path) -> None:
    try:
        from PIL import Image
    except ImportError as exc:  # pragma: no cover - PIL is a test dependency
        raise RuntimeError("PIL is required for the placeholder renderer") from exc
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (2, 2), (255, 255, 255)).save(path)


def _run_powershell(script: str, timeout: int = 120) -> None:
    with tempfile.NamedTemporaryFile("w", suffix=".ps1", delete=False, encoding="utf-8") as handle:
        handle.write(script)
        script_path = Path(handle.name)
    try:
        subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(script_path),
            ],
            check=True,
            capture_output=True,
            timeout=timeout,
        )
    finally:
        script_path.unlink(missing_ok=True)


def render_svg_with_edge(svg_path: Path, output_path: Path) -> None:
    edge = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
    if not edge.is_file():
        raise FileNotFoundError(f"Edge not found at {edge}")
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temp_dir:
        temp = Path(temp_dir)
        svg_copy = temp / "image.svg"
        svg_copy.write_bytes(Path(svg_path).read_bytes())
        wrapper = temp / "wrapper.html"
        wrapper.write_text(
            "<!doctype html><html><head><meta charset='utf-8'>"
            "<style>html,body{margin:0;width:1200px;height:1200px;"
            "background:#d9d9d9}body{display:flex;align-items:center;"
            "justify-content:center}img{width:100%;height:100%;"
            "object-fit:contain}</style></head><body>"
            "<img src='image.svg'></body></html>",
            encoding="utf-8",
        )
        profile = temp / "edge-profile"
        subprocess.run(
            [
                str(edge),
                "--headless=new",
                "--disable-gpu",
                "--no-sandbox",
                f"--user-data-dir={profile}",
                f"--screenshot={output_path.resolve()}",
                "--window-size=1200,1200",
                wrapper.resolve().as_uri(),
            ],
            check=True,
            capture_output=True,
            timeout=120,
        )
    if not output_path.is_file():
        raise RuntimeError("Edge did not write a screenshot")


def render_emf_with_gdi(emf_path: Path, output_path: Path) -> None:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    source = str(Path(emf_path).resolve()).replace("'", "''")
    target = str(output_path.resolve()).replace("'", "''")
    _run_powershell(
        "Add-Type -AssemblyName System.Drawing\n"
        f"$img=[System.Drawing.Image]::FromFile('{source}')\n"
        "$bmp=New-Object System.Drawing.Bitmap($img.Width,$img.Height)\n"
        "$g=[System.Drawing.Graphics]::FromImage($bmp)\n"
        "$g.Clear([System.Drawing.Color]::White)\n"
        "$g.DrawImage($img,0,0,$img.Width,$img.Height)\n"
        f"$bmp.Save('{target}',[System.Drawing.Imaging.ImageFormat]::Png)\n"
        "$g.Dispose(); $bmp.Dispose(); $img.Dispose()\n"
    )


def render_wdp_with_wic(wdp_path: Path, output_path: Path) -> None:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    source = str(Path(wdp_path).resolve()).replace("'", "''")
    target = str(output_path.resolve()).replace("'", "''")
    _run_powershell(
        "Add-Type -AssemblyName PresentationCore\n"
        f"$decoder=[System.Windows.Media.Imaging.BitmapDecoder]::Create("
        f"[Uri]::new('{source}'),'None','OnLoad')\n"
        "$encoder=New-Object System.Windows.Media.Imaging.PngBitmapEncoder\n"
        "$encoder.Frames.Add($decoder.Frames[0])\n"
        f"$stream=[System.IO.File]::Create('{target}')\n"
        "$encoder.Save($stream); $stream.Close()\n"
    )


DEFAULT_RENDERERS: dict[str, Callable[[Path, Path], None]] = {
    "svg": render_svg_with_edge,
    "emf": render_emf_with_gdi,
    "wdp": render_wdp_with_wic,
}


def extract_deck_images(
    path: Path,
    output_dir: Path,
    *,
    renderers: dict[str, Callable[[Path, Path], None]] | None = None,
    selected_media: set[str] | None = None,
) -> DeckResult:
    path = Path(path)
    output_dir = Path(output_dir)
    active = {**DEFAULT_RENDERERS, **(renderers or {})}
    deck_id = deck_id_for(path)
    plans = plan_deck_images(path)
    with zipfile.ZipFile(path) as zf:
        source_sha = hashlib.sha256(path.read_bytes()).hexdigest()
        results: list[MediaResult] = []
        for plan in plans:
            if selected_media is not None and plan.media_name not in selected_media:
                continue
            data = zf.read(plan.media_name)
            output_path = output_dir / plan.output_name
            renderer = plan.strategy
            status = "extracted"
            error = None
            fallback = plan.fallback_media
            try:
                if plan.strategy == "copy":
                    output_path.parent.mkdir(parents=True, exist_ok=True)
                    output_path.write_bytes(data)
                elif plan.strategy == "wdp_raster_fallback":
                    assert fallback is not None
                    output_path.parent.mkdir(parents=True, exist_ok=True)
                    output_path.write_bytes(zf.read(fallback))
                    status = "raster_fallback"
                else:
                    with tempfile.TemporaryDirectory() as temp_dir:
                        temp = Path(temp_dir)
                        source = temp / Path(plan.media_name).name
                        source.write_bytes(data)
                        active_key = {
                            "render_svg": "svg",
                            "render_emf": "emf",
                            "render_wic": "wdp",
                        }[plan.strategy]
                        active[active_key](source, output_path)
                if not output_path.is_file():
                    raise RuntimeError("renderer produced no output")
            except Exception as exc:  # noqa: BLE001
                status = "not_extracted"
                error = str(exc)
            output_sha = (
                hashlib.sha256(output_path.read_bytes()).hexdigest()
                if output_path.is_file()
                else None
            )
            results.append(
                MediaResult(
                    media_name=plan.media_name,
                    extension=plan.extension,
                    sha256=plan.sha256,
                    size=plan.size,
                    slides=plan.slides,
                    role=plan.role,
                    strategy=plan.strategy,
                    output_name=plan.output_name,
                    renderer=renderer,
                    status=status,
                    output_sha256=output_sha,
                    fallback_media=fallback,
                    error=error,
                )
            )
    return DeckResult(
        deck_id=deck_id,
        source_path=path.as_posix(),
        source_sha256=source_sha,
        media=results,
    )


def result_to_dict(result: DeckResult) -> dict:
    return {
        "deck_id": result.deck_id,
        "source_path": result.source_path,
        "source_sha256": result.source_sha256,
        "summary": result.summary,
        "media": [
            {
                "media_name": item.media_name,
                "extension": item.extension,
                "sha256": item.sha256,
                "size": item.size,
                "slides": list(item.slides),
                "role": item.role,
                "strategy": item.strategy,
                "output_name": item.output_name,
                "renderer": item.renderer,
                "status": item.status,
                "output_sha256": item.output_sha256,
                "fallback_media": item.fallback_media,
                "error": item.error,
            }
            for item in result.media
        ],
    }
