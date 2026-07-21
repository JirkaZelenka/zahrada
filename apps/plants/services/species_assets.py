"""Generování profilových fotek a stylizovaných ikon pro druhy rostlin."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    value = (hex_color or '#4CAF50').lstrip('#')
    if len(value) != 6:
        value = '4CAF50'
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))


def _lighten(rgb: tuple[int, int, int], factor: float = 0.35) -> tuple[int, int, int]:
    return tuple(min(255, int(c + (255 - c) * factor)) for c in rgb)


def _darken(rgb: tuple[int, int, int], factor: float = 0.35) -> tuple[int, int, int]:
    return tuple(max(0, int(c * (1 - factor))) for c in rgb)


def _blend(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _draw_ellipse(draw: ImageDraw.ImageDraw, box, fill, outline=None, width=1):
    draw.ellipse(box, fill=fill, outline=outline, width=width)


def _draw_plant_shape(
    draw: ImageDraw.ImageDraw,
    style: str,
    color: tuple[int, int, int],
    cx: int,
    cy: int,
    scale: float,
) -> None:
    """Nakreslí stylizovanou siluetu rostliny / plodu kolem středu (cx, cy)."""
    s = scale
    dark = _darken(color, 0.25)
    light = _lighten(color, 0.25)
    accent = _lighten(color, 0.45)
    green = (67, 160, 71)
    green_d = _darken(green, 0.25)
    stem = (93, 64, 55)

    def leaf(xy, size):
        x, y = xy
        w, h = size
        _draw_ellipse(
            draw, [x - w, y - h, x + w, y + h],
            fill=color, outline=dark, width=max(1, int(s * 0.04)),
        )

    def green_leaf(xy, size):
        x, y = xy
        w, h = size
        _draw_ellipse(
            draw, [x - w, y - h, x + w, y + h],
            fill=green, outline=green_d, width=max(1, int(s * 0.04)),
        )

    # --- rostliny / listy ---
    if style in ('herb', 'leafy', 'feather'):
        draw.line([(cx, cy + int(28 * s)), (cx, cy - int(30 * s))], fill=dark, width=max(2, int(3 * s)))
        for dx, dy, w, h in [
            (-18, -8, 14, 8), (18, -4, 14, 8),
            (-16, 8, 12, 7), (16, 12, 12, 7),
            (-10, -22, 10, 6), (10, -18, 10, 6),
        ]:
            leaf((cx + int(dx * s), cy + int(dy * s)), (int(w * s), int(h * s)))
        if style == 'feather':
            for dy in range(-24, 28, 8):
                leaf((cx - int(12 * s), cy + int(dy * s)), (int(8 * s), int(4 * s)))
                leaf((cx + int(12 * s), cy + int(dy * s)), (int(8 * s), int(4 * s)))

    elif style == 'needle':
        draw.line([(cx, cy + int(30 * s)), (cx, cy - int(32 * s))], fill=dark, width=max(2, int(3 * s)))
        for dy in range(-28, 28, 6):
            draw.line(
                [(cx, cy + int(dy * s)), (cx - int(14 * s), cy + int((dy - 4) * s))],
                fill=color, width=max(1, int(2 * s)),
            )
            draw.line(
                [(cx, cy + int(dy * s)), (cx + int(14 * s), cy + int((dy - 4) * s))],
                fill=light, width=max(1, int(2 * s)),
            )

    elif style == 'grass':
        for dx, tip in [(-14, -28), (-6, -34), (2, -30), (10, -36), (18, -26)]:
            draw.line(
                [(cx + int(dx * s * 0.3), cy + int(28 * s)), (cx + int(dx * s), cy + int(tip * s))],
                fill=color if tip % 8 else light,
                width=max(2, int(3 * s)),
            )

    elif style == 'spike':
        draw.line([(cx, cy + int(30 * s)), (cx, cy - int(10 * s))], fill=dark, width=max(2, int(3 * s)))
        for i in range(8):
            y = cy - int((12 + i * 5) * s)
            r = int((6 - i * 0.3) * s)
            _draw_ellipse(draw, [cx - r, y - r, cx + r, y + r], fill=color if i % 2 else light)
        leaf((cx - int(14 * s), cy + int(10 * s)), (int(12 * s), int(5 * s)))
        leaf((cx + int(14 * s), cy + int(14 * s)), (int(12 * s), int(5 * s)))

    elif style == 'monstera':
        r = int(26 * s)
        _draw_ellipse(draw, [cx - r, cy - r, cx + r, cy + r], fill=color, outline=dark, width=2)
        for dx, dy, w, h in [(-8, -6, 5, 8), (6, 2, 5, 8), (-4, 10, 4, 6), (10, -10, 4, 6)]:
            draw.ellipse(
                [cx + int(dx * s) - int(w * s), cy + int(dy * s) - int(h * s),
                 cx + int(dx * s) + int(w * s), cy + int(dy * s) + int(h * s)],
                fill=_darken(color, 0.45),
            )
        draw.line([(cx, cy + int(28 * s)), (cx, cy + int(8 * s))], fill=dark, width=max(2, int(3 * s)))

    elif style == 'sword':
        for dx in (-12, 0, 12):
            points = [
                (cx + int(dx * s), cy - int(30 * s)),
                (cx + int((dx + 6) * s), cy + int(28 * s)),
                (cx + int((dx - 6) * s), cy + int(28 * s)),
            ]
            draw.polygon(points, fill=color if dx else light, outline=dark)

    elif style == 'vine':
        draw.arc(
            [cx - int(20 * s), cy - int(28 * s), cx + int(20 * s), cy + int(28 * s)],
            start=200, end=340, fill=dark, width=max(2, int(3 * s)),
        )
        for dx, dy in [(-14, -10), (0, -18), (14, -6), (-8, 8), (10, 12)]:
            leaf((cx + int(dx * s), cy + int(dy * s)), (int(10 * s), int(6 * s)))

    elif style == 'aloe':
        for angle_dx, tip_y in [(-20, -8), (-10, -24), (0, -30), (10, -24), (20, -8)]:
            points = [
                (cx, cy + int(24 * s)),
                (cx + int(angle_dx * s), cy + int(tip_y * s)),
                (cx + int(angle_dx * 0.3 * s), cy + int(24 * s)),
            ]
            draw.polygon(points, fill=color if angle_dx % 20 else light, outline=dark)

    elif style == 'cactus':
        body = [cx - int(12 * s), cy - int(20 * s), cx + int(12 * s), cy + int(28 * s)]
        draw.rounded_rectangle(body, radius=int(10 * s), fill=color, outline=dark, width=2)
        arm = [cx + int(10 * s), cy - int(4 * s), cx + int(26 * s), cy + int(14 * s)]
        draw.rounded_rectangle(arm, radius=int(8 * s), fill=light, outline=dark, width=2)
        for y in range(-16, 24, 8):
            draw.line([(cx - int(8 * s), cy + int(y * s)), (cx - int(14 * s), cy + int((y - 3) * s))], fill=dark, width=1)
            draw.line([(cx + int(8 * s), cy + int(y * s)), (cx + int(14 * s), cy + int((y - 3) * s))], fill=dark, width=1)

    elif style == 'rosette':
        for i, r in enumerate([22, 16, 10, 5]):
            c = color if i % 2 == 0 else light
            _draw_ellipse(
                draw,
                [cx - int(r * s), cy - int(r * s), cx + int(r * s), cy + int(r * s)],
                fill=c, outline=dark,
            )

    elif style == 'flower':
        for dx, dy in [(-14, 0), (14, 0), (0, -14), (0, 14), (-10, -10), (10, -10), (-10, 10), (10, 10)]:
            _draw_ellipse(
                draw,
                [cx + int(dx * s) - int(8 * s), cy + int(dy * s) - int(8 * s),
                 cx + int(dx * s) + int(8 * s), cy + int(dy * s) + int(8 * s)],
                fill=color,
            )
        _draw_ellipse(
            draw,
            [cx - int(7 * s), cy - int(7 * s), cx + int(7 * s), cy + int(7 * s)],
            fill=accent, outline=dark,
        )
        draw.line([(cx, cy + int(8 * s)), (cx, cy + int(30 * s))], fill=dark, width=max(2, int(2 * s)))
        leaf((cx - int(12 * s), cy + int(20 * s)), (int(10 * s), int(5 * s)))

    elif style == 'bush':
        for dx, dy, r in [(-12, 4, 16), (12, 4, 16), (0, -8, 18), (-8, -14, 12), (8, -14, 12)]:
            _draw_ellipse(
                draw,
                [cx + int(dx * s) - int(r * s), cy + int(dy * s) - int(r * s),
                 cx + int(dx * s) + int(r * s), cy + int(dy * s) + int(r * s)],
                fill=color if dx else light,
            )
        draw.rectangle(
            [cx - int(4 * s), cy + int(16 * s), cx + int(4 * s), cy + int(30 * s)],
            fill=dark,
        )

    # --- plody / zelenina (ikona = plod) ---
    elif style == 'tomato':
        # červené rajče se stopkou a kalichem
        r = int(22 * s)
        _draw_ellipse(draw, [cx - r, cy - r + int(6 * s), cx + r, cy + r + int(6 * s)], fill=color, outline=dark, width=2)
        _draw_ellipse(
            draw,
            [cx - int(8 * s), cy - int(2 * s), cx - int(2 * s), cy + int(8 * s)],
            fill=accent,
        )
        # kalich
        for dx in (-10, 0, 10):
            draw.polygon(
                [
                    (cx, cy - int(14 * s)),
                    (cx + int(dx * s), cy - int(24 * s)),
                    (cx + int(dx * 0.4 * s), cy - int(12 * s)),
                ],
                fill=green,
            )
        draw.line([(cx, cy - int(22 * s)), (cx, cy - int(30 * s))], fill=stem, width=max(2, int(2 * s)))

    elif style == 'pepper':  # paprika — zvonková
        body = [
            (cx - int(16 * s), cy - int(6 * s)),
            (cx - int(18 * s), cy + int(8 * s)),
            (cx - int(12 * s), cy + int(24 * s)),
            (cx + int(12 * s), cy + int(24 * s)),
            (cx + int(18 * s), cy + int(8 * s)),
            (cx + int(16 * s), cy - int(6 * s)),
            (cx + int(6 * s), cy - int(14 * s)),
            (cx - int(6 * s), cy - int(14 * s)),
        ]
        draw.polygon(body, fill=color, outline=dark)
        _draw_ellipse(
            draw,
            [cx - int(7 * s), cy - int(2 * s), cx - int(1 * s), cy + int(10 * s)],
            fill=accent,
        )
        # stopka + lístek
        draw.rectangle(
            [cx - int(3 * s), cy - int(28 * s), cx + int(3 * s), cy - int(12 * s)],
            fill=stem,
        )
        green_leaf((cx + int(12 * s), cy - int(20 * s)), (int(9 * s), int(5 * s)))

    elif style == 'chilli':
        # tenké zahnuté chilli
        points = [
            (cx - int(6 * s), cy - int(18 * s)),
            (cx + int(4 * s), cy - int(10 * s)),
            (cx + int(10 * s), cy + int(6 * s)),
            (cx + int(4 * s), cy + int(22 * s)),
            (cx - int(6 * s), cy + int(10 * s)),
            (cx - int(12 * s), cy - int(4 * s)),
        ]
        draw.polygon(points, fill=color, outline=dark)
        _draw_ellipse(
            draw,
            [cx - int(4 * s), cy - int(8 * s), cx + int(2 * s), cy + int(2 * s)],
            fill=accent,
        )
        draw.line([(cx - int(2 * s), cy - int(18 * s)), (cx - int(2 * s), cy - int(28 * s))], fill=stem, width=2)
        green_leaf((cx + int(8 * s), cy - int(24 * s)), (int(7 * s), int(4 * s)))

    elif style == 'strawberry':
        # srdíčková jahoda se semínky a lístky
        berry = [
            (cx, cy - int(10 * s)),
            (cx + int(18 * s), cy - int(2 * s)),
            (cx + int(16 * s), cy + int(14 * s)),
            (cx, cy + int(26 * s)),
            (cx - int(16 * s), cy + int(14 * s)),
            (cx - int(18 * s), cy - int(2 * s)),
        ]
        draw.polygon(berry, fill=color, outline=dark)
        seed = _lighten(color, 0.55)
        for dx, dy in [(-8, 0), (8, 0), (0, 8), (-6, 10), (6, 10), (-4, 16), (4, 16), (0, 18)]:
            _draw_ellipse(
                draw,
                [cx + int(dx * s) - int(1.5 * s), cy + int(dy * s) - int(1.5 * s),
                 cx + int(dx * s) + int(1.5 * s), cy + int(dy * s) + int(1.5 * s)],
                fill=seed,
            )
        for dx in (-12, 0, 12):
            draw.polygon(
                [
                    (cx, cy - int(10 * s)),
                    (cx + int(dx * s), cy - int(24 * s)),
                    (cx + int(dx * 0.35 * s), cy - int(8 * s)),
                ],
                fill=green,
            )

    elif style == 'blueberry':
        # shluk borůvek
        positions = [(-12, 2), (12, 2), (0, -10), (-8, 16), (8, 16), (0, 12)]
        for i, (dx, dy) in enumerate(positions):
            r = int((11 if i < 3 else 9) * s)
            c = color if i % 2 == 0 else light
            _draw_ellipse(
                draw,
                [cx + int(dx * s) - r, cy + int(dy * s) - r,
                 cx + int(dx * s) + r, cy + int(dy * s) + r],
                fill=c, outline=dark, width=2,
            )
            # kalíšek nahoře
            draw.ellipse(
                [cx + int(dx * s) - int(3 * s), cy + int(dy * s) - r,
                 cx + int(dx * s) + int(3 * s), cy + int(dy * s) - r + int(5 * s)],
                fill=_darken(c, 0.35),
            )
        green_leaf((cx - int(18 * s), cy - int(18 * s)), (int(10 * s), int(5 * s)))
        green_leaf((cx + int(18 * s), cy - int(16 * s)), (int(10 * s), int(5 * s)))

    elif style == 'fig':
        # kapkovitý fík
        body = [
            (cx, cy - int(18 * s)),
            (cx + int(16 * s), cy - int(2 * s)),
            (cx + int(14 * s), cy + int(16 * s)),
            (cx, cy + int(26 * s)),
            (cx - int(14 * s), cy + int(16 * s)),
            (cx - int(16 * s), cy - int(2 * s)),
        ]
        draw.polygon(body, fill=color, outline=dark)
        _draw_ellipse(
            draw,
            [cx - int(8 * s), cy - int(4 * s), cx - int(1 * s), cy + int(10 * s)],
            fill=accent,
        )
        # otvor nahoře
        draw.ellipse(
            [cx - int(4 * s), cy - int(20 * s), cx + int(4 * s), cy - int(12 * s)],
            fill=_darken(color, 0.4),
        )
        draw.line([(cx, cy - int(20 * s)), (cx, cy - int(28 * s))], fill=stem, width=2)
        green_leaf((cx + int(14 * s), cy - int(22 * s)), (int(10 * s), int(6 * s)))

    elif style == 'citrus':
        r = int(22 * s)
        _draw_ellipse(draw, [cx - r, cy - r + int(4 * s), cx + r, cy + r + int(4 * s)], fill=color, outline=dark, width=2)
        _draw_ellipse(
            draw,
            [cx - int(10 * s), cy - int(6 * s), cx - int(2 * s), cy + int(6 * s)],
            fill=accent,
        )
        draw.line([(cx, cy - int(18 * s)), (cx, cy - int(28 * s))], fill=stem, width=2)
        green_leaf((cx + int(16 * s), cy - int(20 * s)), (int(11 * s), int(6 * s)))

    elif style == 'cucumber':
        # podlouhlá okurka
        body = [cx - int(12 * s), cy - int(26 * s), cx + int(12 * s), cy + int(26 * s)]
        draw.rounded_rectangle(body, radius=int(12 * s), fill=color, outline=dark, width=2)
        for y in range(-18, 20, 8):
            draw.arc(
                [cx - int(10 * s), cy + int(y * s) - int(4 * s),
                 cx + int(10 * s), cy + int(y * s) + int(4 * s)],
                start=200, end=340, fill=dark, width=1,
            )
        _draw_ellipse(
            draw,
            [cx - int(6 * s), cy - int(14 * s), cx - int(1 * s), cy - int(2 * s)],
            fill=accent,
        )
        draw.line([(cx, cy - int(26 * s)), (cx, cy - int(32 * s))], fill=stem, width=2)

    elif style == 'pea':
        # lusky hrachu
        pod = [cx - int(8 * s), cy - int(26 * s), cx + int(8 * s), cy + int(22 * s)]
        draw.rounded_rectangle(pod, radius=int(8 * s), fill=color, outline=dark, width=2)
        for dy in (-14, -2, 10):
            r = int(5 * s)
            _draw_ellipse(
                draw,
                [cx - r, cy + int(dy * s) - r, cx + r, cy + int(dy * s) + r],
                fill=light, outline=dark,
            )
        # druhý lusk mírně vzadu
        draw.rounded_rectangle(
            [cx + int(10 * s), cy - int(18 * s), cx + int(22 * s), cy + int(16 * s)],
            radius=int(6 * s), fill=_darken(color, 0.1), outline=dark, width=1,
        )
        green_leaf((cx - int(16 * s), cy - int(20 * s)), (int(9 * s), int(5 * s)))

    elif style == 'lettuce':
        # hlávka salátu — vrstvené zvlněné listy
        for i, (dx, dy, rw, rh) in enumerate([
            (0, 4, 24, 20), (-10, -2, 16, 14), (10, -2, 16, 14),
            (0, -10, 14, 12), (-6, 10, 12, 10), (6, 10, 12, 10),
        ]):
            c = color if i % 2 == 0 else light
            _draw_ellipse(
                draw,
                [cx + int(dx * s) - int(rw * s), cy + int(dy * s) - int(rh * s),
                 cx + int(dx * s) + int(rw * s), cy + int(dy * s) + int(rh * s)],
                fill=c, outline=dark,
            )
        # střed
        _draw_ellipse(
            draw,
            [cx - int(6 * s), cy - int(4 * s), cx + int(6 * s), cy + int(6 * s)],
            fill=accent,
        )

    elif style == 'arugula':
        # dva zubaté listy rukoly (oak-leaf tvar)
        def jagged_leaf(base_x, lean, fill):
            # tip at top, lobes on sides
            pts = [
                (base_x + int(2 * lean * s), cy - int(28 * s)),  # tip
                (base_x + int(14 * lean * s), cy - int(18 * s)),
                (base_x + int(6 * lean * s), cy - int(14 * s)),
                (base_x + int(16 * lean * s), cy - int(4 * s)),
                (base_x + int(6 * lean * s), cy + int(2 * s)),
                (base_x + int(14 * lean * s), cy + int(12 * s)),
                (base_x + int(4 * lean * s), cy + int(18 * s)),
                (base_x, cy + int(26 * s)),  # base
                (base_x - int(4 * lean * s), cy + int(18 * s)),
                (base_x - int(12 * lean * s), cy + int(10 * s)),
                (base_x - int(4 * lean * s), cy + int(2 * s)),
                (base_x - int(14 * lean * s), cy - int(6 * s)),
                (base_x - int(4 * lean * s), cy - int(14 * s)),
                (base_x - int(12 * lean * s), cy - int(20 * s)),
            ]
            draw.polygon(pts, fill=fill, outline=dark)
            # midrib
            draw.line(
                [(base_x, cy + int(22 * s)), (base_x + int(2 * lean * s), cy - int(24 * s))],
                fill=dark, width=max(1, int(1.5 * s)),
            )

        jagged_leaf(cx - int(10 * s), -1, color)
        jagged_leaf(cx + int(12 * s), 1, light)

    elif style == 'radish':
        # kulatá ředkvička s bílou špičkou a natí
        r = int(18 * s)
        _draw_ellipse(
            draw,
            [cx - r, cy - int(4 * s), cx + r, cy + int(32 * s)],
            fill=color, outline=dark, width=2,
        )
        # bílá špička
        tip = _lighten((245, 245, 245), 0)
        draw.polygon(
            [
                (cx - int(10 * s), cy + int(24 * s)),
                (cx + int(10 * s), cy + int(24 * s)),
                (cx, cy + int(34 * s)),
            ],
            fill=tip, outline=dark,
        )
        _draw_ellipse(
            draw,
            [cx - int(8 * s), cy + int(2 * s), cx - int(2 * s), cy + int(12 * s)],
            fill=accent,
        )
        # nať
        for dx, tip_y in [(-10, -28), (0, -32), (10, -26)]:
            draw.line(
                [(cx, cy - int(2 * s)), (cx + int(dx * s), cy + int(tip_y * s))],
                fill=green, width=max(2, int(2 * s)),
            )

    elif style == 'root':  # fallback = radish-like
        _draw_plant_shape(draw, 'radish', color, cx, cy, scale)

    elif style == 'berry':  # fallback = blueberry
        _draw_plant_shape(draw, 'blueberry', color, cx, cy, scale)

    else:
        _draw_plant_shape(draw, 'leafy', color, cx, cy, scale)


def generate_icon(style: str, color_hex: str, size: int = 128) -> Image.Image:
    """Čtvercová stylizovaná ikona s průhledným pozadím."""
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    color = _hex_to_rgb(color_hex)
    pad = int(size * 0.06)
    draw.ellipse([pad, pad, size - pad, size - pad], fill=(*_lighten(color, 0.75), 220))
    _draw_plant_shape(draw, style or 'leafy', color, size // 2, size // 2, size / 96)
    return img


def generate_profile_photo(
    style: str,
    color_hex: str,
    name: str = '',
    size: int = 512,
) -> Image.Image:
    """Profilová fotka – soft gradient + stylizovaná rostlina/plod + rámeček."""
    color = _hex_to_rgb(color_hex)
    top = _lighten(color, 0.55)
    bottom = _blend(_lighten(color, 0.2), (245, 240, 230), 0.35)

    img = Image.new('RGB', (size, size))
    draw = ImageDraw.Draw(img)
    for y in range(size):
        t = y / max(1, size - 1)
        c = _blend(top, bottom, t)
        draw.line([(0, y), (size, y)], fill=c)

    overlay = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.ellipse(
        [int(size * 0.55), int(size * -0.1), int(size * 1.1), int(size * 0.45)],
        fill=(*_lighten(color, 0.35), 60),
    )
    od.ellipse(
        [int(size * -0.2), int(size * 0.55), int(size * 0.45), int(size * 1.15)],
        fill=(*_darken(color, 0.1), 40),
    )
    img = Image.alpha_composite(img.convert('RGBA'), overlay)

    plant_layer = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    pd = ImageDraw.Draw(plant_layer)
    # Plody bez květináče — kreslíme o něco níž a větší
    fruit_styles = {
        'tomato', 'pepper', 'chilli', 'strawberry', 'blueberry', 'fig',
        'citrus', 'cucumber', 'pea', 'lettuce', 'arugula', 'radish', 'root', 'berry',
    }
    cy = int(size * (0.52 if (style or '') in fruit_styles else 0.48))
    _draw_plant_shape(pd, style or 'leafy', color, size // 2, cy, size / 110)
    img = Image.alpha_composite(img, plant_layer)

    if (style or '') not in fruit_styles:
        pot = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        pot_draw = ImageDraw.Draw(pot)
        pot_color = (121, 85, 72)
        pot_draw.polygon(
            [
                (int(size * 0.32), int(size * 0.72)),
                (int(size * 0.68), int(size * 0.72)),
                (int(size * 0.62), int(size * 0.90)),
                (int(size * 0.38), int(size * 0.90)),
            ],
            fill=(*pot_color, 210),
        )
        pot_draw.rectangle(
            [int(size * 0.30), int(size * 0.68), int(size * 0.70), int(size * 0.74)],
            fill=(*_lighten(pot_color, 0.15), 230),
        )
        img = Image.alpha_composite(img, pot)

    frame = ImageDraw.Draw(img)
    margin = int(size * 0.035)
    frame.rounded_rectangle(
        [margin, margin, size - margin, size - margin],
        radius=int(size * 0.04),
        outline=(46, 125, 50),
        width=max(3, int(size * 0.015)),
    )

    if name:
        try:
            font = ImageFont.truetype('arial.ttf', size=max(18, size // 18))
        except OSError:
            font = ImageFont.load_default()
        text_layer = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        td = ImageDraw.Draw(text_layer)
        bbox = td.textbbox((0, 0), name, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        tx = (size - tw) // 2
        ty = int(size * 0.92) - th
        td.rounded_rectangle(
            [tx - 10, ty - 4, tx + tw + 10, ty + th + 6],
            radius=8,
            fill=(255, 255, 255, 200),
        )
        td.text((tx, ty), name, fill=(33, 37, 41, 255), font=font)
        img = Image.alpha_composite(img, text_layer)

    return img.filter(ImageFilter.SMOOTH_MORE).convert('RGB')


def save_species_assets(
    slug: str,
    style: str,
    color_hex: str,
    name: str,
    output_dir: Path,
) -> tuple[Path, Path]:
    """Uloží photo + icon PNG jako {slug}.png do podsložek photos/ a icons/."""
    photos_dir = output_dir / 'photos'
    icons_dir = output_dir / 'icons'
    photos_dir.mkdir(parents=True, exist_ok=True)
    icons_dir.mkdir(parents=True, exist_ok=True)
    photo_path = photos_dir / f'{slug}.png'
    icon_path = icons_dir / f'{slug}.png'
    generate_profile_photo(style, color_hex, name=name).save(photo_path, 'PNG')
    generate_icon(style, color_hex).save(icon_path, 'PNG')
    return photo_path, icon_path


# Klíčová slova → preferovaný styl ikony
_NAME_STYLE_HINTS: list[tuple[tuple[str, ...], str]] = [
    (('bazalk', 'basil', 'ocimum'), 'herb'),
    (('mát', 'mata', 'mentha', 'mint'), 'herb'),
    (('oregan', 'majorán', 'majoran', 'meduň', 'medun', 'koriandr', 'petržel', 'petrzel'), 'herb'),
    (('rajč', 'tomato', 'cherry'), 'tomato'),
    (('paprik', 'pepper', 'capsicum'), 'pepper'),
    (('chilli', 'chili', 'feferon'), 'chilli'),
    (('jahod', 'strawber'), 'strawberry'),
    (('borův', 'boruv', 'blueberr'), 'blueberry'),
    (('fíkov', 'fikov', 'fík', 'fig'), 'fig'),
    (('citron', 'mandarin', 'pomeranč', 'citrus', 'limet'), 'citrus'),
    (('okurk', 'cucumber'), 'cucumber'),
    (('hrách', 'hrach', 'pea'), 'pea'),
    (('salát', 'salat', 'lettuce'), 'lettuce'),
    (('rukol', 'arugula', 'rocket'), 'arugula'),
    (('ředkv', 'redkv', 'radish'), 'radish'),
    (('aloe',), 'aloe'),
    (('kaktus', 'cactus'), 'cactus'),
    (('echever', 'sukulent', 'succulent'), 'rosette'),
    (('monstera',), 'monstera'),
    (('sansev', 'hadí'), 'sword'),
    (('pothos', 'potos', 'epiprem'), 'vine'),
    (('levand', 'lavender'), 'spike'),
    (('šalvěj', 'salvej', 'sage'), 'leafy'),
    (('rozmar', 'tymian', 'tymián', 'estragon'), 'needle'),
    (('pažit', 'pazit', 'chives', 'chlorofyt', 'zelenec'), 'grass'),
    (('pelargon', 'muškát', 'muskat', 'petúni', 'petuni', 'begon', 'lobelk', 'macešk', 'macesk', 'afrik', 'kalancho'), 'flower'),
    (('hortenz', 'oleandr', 'spathiphyl', 'lopatkov'), 'flower'),
    (('buxus', 'zimostráz'), 'bush'),
    (('fíkus', 'fikus', 'lyrata'), 'leafy'),
    (('kalate', 'calathea', 'zz '), 'feather'),
]

_PALETTE = [
    '#2E7D32', '#43A047', '#66BB6A', '#7CB342', '#8BC34A', '#9CCC65',
    '#E53935', '#D32F2F', '#E91E63', '#EC407A', '#FB8C00', '#FFA000',
    '#FDD835', '#FF9800', '#7E57C2', '#5C6BC0', '#42A5F5', '#00897B',
    '#6A1B9A', '#8D6E63', '#558B2F', '#33691E', '#1B5E20', '#3949AB',
]

_ALL_STYLES = [
    'herb', 'leafy', 'needle', 'grass', 'spike', 'tomato', 'pepper', 'chilli',
    'strawberry', 'blueberry', 'fig', 'citrus', 'cucumber', 'pea', 'lettuce',
    'arugula', 'radish', 'monstera', 'sword', 'vine', 'aloe', 'cactus',
    'rosette', 'flower', 'bush', 'feather',
]


def _normalize_name(name: str) -> str:
    return (name or '').strip().lower()


def suggest_style_for_name(name: str) -> str | None:
    """Vrátí styl podle názvu, nebo None pokud tip není jistý."""
    n = _normalize_name(name)
    if not n:
        return None
    for keywords, style in _NAME_STYLE_HINTS:
        if any(k in n for k in keywords):
            return style
    return None


def suggest_visuals(
    name: str,
    *,
    variant: int = 0,
    style: str | None = None,
    color: str | None = None,
    mode: str = 'both',
) -> dict:
    """
    Navrhne styl + barvu a vygeneruje photo/icon jako PNG bytes.

    mode:
      - both  – nový styl i barva (výchozí)
      - style – nový styl/silueta, barvu zachová (pokud je daná)
      - color – nová barva, styl zachová (pokud je daný)
    variant = číslo opakování pro různé výsledky.
    """
    import hashlib
    import colorsys

    mode = (mode or 'both').strip().lower()
    if mode not in ('both', 'style', 'color'):
        mode = 'both'

    n = _normalize_name(name) or 'rostlina'
    digest = hashlib.md5(f'{n}:{mode}:{variant}'.encode('utf-8')).hexdigest()
    seed = int(digest[:8], 16)

    def _pick_style(v: int) -> str:
        hinted = suggest_style_for_name(name)
        # U mode=style vždy střídej i mezi tipem a alternativami
        if hinted and mode != 'style':
            return hinted
        if hinted and v == 0:
            return hinted
        # Cyklicky další styly (tip jako první, pak ostatní)
        pool = [hinted] + [s for s in _ALL_STYLES if s != hinted] if hinted else list(_ALL_STYLES)
        return pool[v % len(pool)]

    def _pick_color(v: int) -> str:
        base = _PALETTE[(seed + v) % len(_PALETTE)]
        r, g, b = _hex_to_rgb(base)
        h, s, vv = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        h = (h + (v * 0.09) + ((seed % 20) * 0.01)) % 1.0
        s = min(0.95, max(0.35, s + ((v % 3) - 1) * 0.06))
        vv = min(0.9, max(0.4, vv))
        rr, gg, bb = colorsys.hsv_to_rgb(h, s, vv)
        return '#{:02X}{:02X}{:02X}'.format(int(rr * 255), int(gg * 255), int(bb * 255))

    def _normalize_color(c: str | None) -> str | None:
        if not c:
            return None
        c = c.strip()
        if not c.startswith('#'):
            c = f'#{c}'
        if len(c) != 7:
            return None
        return c.upper()

    locked_style = style if style in _ALL_STYLES else None
    locked_color = _normalize_color(color)

    if mode == 'style':
        chosen_style = _pick_style(variant)
        color_hex = locked_color or _pick_color(0)
    elif mode == 'color':
        chosen_style = locked_style or _pick_style(0)
        color_hex = _pick_color(variant)
    else:  # both
        chosen_style = locked_style or _pick_style(variant)
        color_hex = locked_color or _pick_color(variant)

    display_name = (name or '').strip()
    photo = generate_profile_photo(chosen_style, color_hex, name=display_name)
    icon = generate_icon(chosen_style, color_hex)

    from io import BytesIO

    photo_buf = BytesIO()
    icon_buf = BytesIO()
    photo.save(photo_buf, format='PNG')
    icon.save(icon_buf, format='PNG')
    return {
        'style': chosen_style,
        'color': color_hex,
        'mode': mode,
        'photo_png': photo_buf.getvalue(),
        'icon_png': icon_buf.getvalue(),
    }


def available_icon_styles() -> list[str]:
    return list(_ALL_STYLES)
