"""Generate small, playful mascot GIFs for the companion UI.

These are bespoke flat illustrations (not build instructions). Each GIF bakes in
its own pastel card background so it stays crisp without GIF transparency
fringes. Output lives in ``web/public/media/fun`` and is served by the app at
``/fun/<name>.gif``.
"""

from __future__ import annotations

import math

from PIL import Image, ImageDraw

from bioglow.config import REPO_ROOT

OUT = REPO_ROOT / "web" / "public" / "media" / "fun"
SCALE = 4
WIDTH, HEIGHT = 360, 280


def _canvas(background: str) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    image = Image.new("RGB", (WIDTH * SCALE, HEIGHT * SCALE), background)
    draw = ImageDraw.Draw(image)
    return image, draw


def _s(value: float) -> int:
    return int(round(value * SCALE))


def _box(x: float, y: float, w: float, h: float) -> tuple[int, int, int, int]:
    return (_s(x), _s(y), _s(x + w), _s(y + h))


def _ellipse(
    draw: ImageDraw.ImageDraw,
    x: float,
    y: float,
    w: float,
    h: float,
    fill: str,
    outline: str | None = None,
    width: float = 0,
) -> None:
    draw.ellipse(_box(x, y, w, h), fill=fill, outline=outline, width=_s(width))


def _round(
    draw: ImageDraw.ImageDraw,
    x: float,
    y: float,
    w: float,
    h: float,
    radius: float,
    fill: str,
    outline: str | None = None,
    width: float = 0,
) -> None:
    draw.rounded_rectangle(
        _box(x, y, w, h),
        radius=_s(radius),
        fill=fill,
        outline=outline,
        width=_s(width),
    )


def _line(
    draw: ImageDraw.ImageDraw,
    points: list[tuple[float, float]],
    fill: str,
    width: float,
) -> None:
    draw.line(
        [(_s(x), _s(y)) for x, y in points],
        fill=fill,
        width=_s(width),
        joint="curve",
    )


def _frame_background(
    image: Image.Image,
    background: str,
    dot: str,
    accent: str,
) -> None:
    draw = ImageDraw.Draw(image)
    _round(draw, 10, 10, WIDTH - 20, HEIGHT - 20, 26, background, dot, 1.5)
    for row in range(4):
        for col in range(6):
            x = 42 + col * 56 + (28 if row % 2 else 0)
            y = 38 + row * 58
            _ellipse(draw, x, y, 4, 4, accent)
    _ellipse(draw, 292, 30, 18, 18, accent)


def _face(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    blink: bool,
    look: float,
    mouth: float = 1.0,
) -> None:
    # eyes
    for side in (-1, 1):
        ex = cx + side * 20 - 11
        _ellipse(draw, ex, cy - 12, 22, 26, "#ffffff", "#17352e", 2.2)
        if blink:
            _line(draw, [(ex + 4, cy), (ex + 18, cy)], "#17352e", 2.4)
        else:
            _ellipse(
                draw,
                ex + 8 + look,
                cy - 5,
                9,
                12,
                "#17352e",
            )
            _ellipse(draw, ex + 10 + look, cy - 3, 3, 4, "#ffffff")
    # cheeks
    _ellipse(draw, cx - 46, cy + 12, 14, 9, "#ff9db0")
    _ellipse(draw, cx + 32, cy + 12, 14, 9, "#ff9db0")
    # smile
    draw.arc(
        _box(cx - 15, cy + 8, 30, 16 + mouth * 6),
        start=10,
        end=170,
        fill="#17352e",
        width=_s(2.4),
    )


def _sparkle(draw: ImageDraw.ImageDraw, x: float, y: float, size: float) -> None:
    _line(draw, [(x - size, y), (x + size, y)], "#ffb020", 2.2)
    _line(draw, [(x, y - size), (x, y + size)], "#ffb020", 2.2)


def sprout_frames() -> list[Image.Image]:
    frames: list[Image.Image] = []
    total = 16
    for index in range(total):
        phase = index / total * math.tau
        bounce = math.sin(phase) * 10
        image, _ = _canvas("#dff6e6")
        _frame_background(image, "#dff6e6", "#b9e7c9", "#8fdcae")
        draw = ImageDraw.Draw(image)

        cy = 168 + bounce
        # feet
        _ellipse(draw, 141, cy + 54, 28, 14, "#0e8a5f", "#0b5d3b", 2.6)
        _ellipse(draw, 191, cy + 54, 28, 14, "#0e8a5f", "#0b5d3b", 2.6)
        # body
        _ellipse(draw, 118, cy - 60, 124, 126, "#2fb56a", "#0b5d3b", 3.4)
        # leaf sprout
        _line(draw, [(180, cy - 58), (180, cy - 88)], "#0b5d3b", 3)
        _ellipse(draw, 150, cy - 108, 34, 22, "#7bd44b", "#0b5d3b", 2.4)
        _ellipse(draw, 178, cy - 112, 36, 24, "#a8d948", "#0b5d3b", 2.4)
        # arms
        wave = math.sin(phase * 2) * 18
        _line(draw, [(124, cy + 6), (100, cy - 8 + wave)], "#0b5d3b", 5)
        _ellipse(draw, 92, cy - 16 + wave, 16, 16, "#2fb56a", "#0b5d3b", 2.4)
        _line(draw, [(236, cy + 6), (260, cy + 14)], "#0b5d3b", 5)
        _ellipse(draw, 253, cy + 8, 16, 16, "#2fb56a", "#0b5d3b", 2.4)

        blink = index in (7, 8)
        _face(draw, 180, cy - 8, blink, math.sin(phase) * 3)
        if index in (3, 4, 11, 12):
            _sparkle(draw, 84, 78, 7)
            _sparkle(draw, 276, 62, 6)
        frames.append(image.resize((WIDTH, HEIGHT), Image.LANCZOS))
    return frames


def worm_frames() -> list[Image.Image]:
    frames: list[Image.Image] = []
    total = 18
    for index in range(total):
        phase = index / total * math.tau
        rise = (math.sin(phase - math.pi / 2) + 1) / 2
        sway = math.sin(phase * 2) * 8
        image, _ = _canvas("#ffe6d5")
        _frame_background(image, "#ffe6d5", "#ffc9ab", "#ffb08c")
        draw = ImageDraw.Draw(image)

        base_x = 180
        base_y = 232
        segments = 5
        top_y = base_y - (36 + rise * 92)
        for segment in range(segments):
            t = segment / (segments - 1)
            x = base_x + sway * t - 24 + math.sin(phase + t * 2) * 4
            y = base_y - (base_y - top_y) * t - 24
            _ellipse(draw, x, y, 48, 48, "#f06a8a", "#8a2340", 2.6)

        head_x = base_x + sway - 24
        head_y = top_y - 26
        _ellipse(draw, head_x, head_y, 54, 54, "#f06a8a", "#8a2340", 2.8)
        blink = index in (8, 9)
        _face(draw, base_x + sway, head_y + 20, blink, sway / 12)
        # antennae
        _line(draw, [(head_x + 12, head_y + 6), (head_x + 2, head_y - 12)], "#8a2340", 2.2)
        _line(draw, [(head_x + 42, head_y + 6), (head_x + 52, head_y - 12)], "#8a2340", 2.2)
        _ellipse(draw, head_x - 1, head_y - 18, 8, 8, "#ffd166", "#8a2340", 1.8)
        _ellipse(draw, head_x + 47, head_y - 18, 8, 8, "#ffd166", "#8a2340", 1.8)

        # soil mound over the body base
        _ellipse(draw, 78, 208, 204, 78, "#a9714b", "#6f4527", 3)
        for pebble in range(7):
            px = 92 + pebble * 28
            py = 226 + math.sin(pebble * 1.7) * 12
            _ellipse(draw, px, py, 9, 6, "#c98d63")
        frames.append(image.resize((WIDTH, HEIGHT), Image.LANCZOS))
    return frames


def robot_frames() -> list[Image.Image]:
    frames: list[Image.Image] = []
    total = 16
    for index in range(total):
        phase = index / total * math.tau
        bob = math.sin(phase) * 4
        image, _ = _canvas("#ddf3ff")
        _frame_background(image, "#ddf3ff", "#b9e3f7", "#8fd1f2")
        draw = ImageDraw.Draw(image)

        cx, cy = 180, 172 + bob
        # legs
        _round(draw, cx - 34, cy + 52, 26, 30, 8, "#2f7fc4", "#14507a", 2.6)
        _round(draw, cx + 8, cy + 52, 26, 30, 8, "#2f7fc4", "#14507a", 2.6)
        # body
        _round(draw, cx - 58, cy - 18, 116, 84, 20, "#3fa9f5", "#14507a", 3.2)
        _round(draw, cx - 24, cy + 6, 48, 34, 10, "#d6f1fb", "#14507a", 2.2)
        # dial lights
        for light, color in enumerate(("#ffb020", "#f2526b", "#a8d948")):
            _ellipse(draw, cx - 14 + light * 12, cy + 18, 7, 7, color)
        # head
        _round(draw, cx - 42, cy - 78, 84, 66, 18, "#bde7ff", "#14507a", 3)
        # eyes
        blink = index in (6, 7)
        for side in (-1, 1):
            ex = cx + side * 18 - 10
            _ellipse(draw, ex, cy - 56, 20, 22, "#17352e")
            if not blink:
                _ellipse(draw, ex + 7, cy - 51, 6, 7, "#ffffff")
            else:
                _line(draw, [(ex + 3, cy - 45), (ex + 17, cy - 45)], "#17352e", 2.4)
        _line(draw, [(cx, cy - 78), (cx, cy - 96)], "#14507a", 3)
        antenna_on = index % 4 < 2
        _ellipse(
            draw,
            cx - 8,
            cy - 108,
            16,
            16,
            "#ffb020" if antenna_on else "#f2526b",
            "#14507a",
            2.2,
        )
        # arms
        wave = math.sin(phase * 2) * 18
        _line(draw, [(cx - 58, cy + 6), (cx - 84, cy + 18)], "#14507a", 5)
        _ellipse(draw, cx - 92, cy + 12, 16, 16, "#3fa9f5", "#14507a", 2.4)
        _line(draw, [(cx + 58, cy + 6), (cx + 84, cy - 6 + wave)], "#14507a", 5)
        _ellipse(draw, cx + 76, cy - 14 + wave, 16, 16, "#3fa9f5", "#14507a", 2.4)
        frames.append(image.resize((WIDTH, HEIGHT), Image.LANCZOS))
    return frames


def save(frames: list[Image.Image], name: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / name
    frames[0].save(
        target,
        save_all=True,
        append_images=frames[1:],
        duration=110,
        loop=0,
        optimize=False,
    )
    print(f"{target.relative_to(REPO_ROOT)}: {len(frames)} frames")


def main() -> None:
    save(sprout_frames(), "sprout-bounce.gif")
    save(worm_frames(), "worm-peek.gif")
    save(robot_frames(), "robo-boop.gif")


if __name__ == "__main__":
    main()
