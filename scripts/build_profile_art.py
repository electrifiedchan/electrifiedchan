"""Generate original pixel solar-system artwork and cache the tech icon strips.

Run: python scripts/build_profile_art.py [--refresh-icons]
Requires Pillow; install scripts/requirements.txt first.
"""

from __future__ import annotations

import argparse
import math
import random
from pathlib import Path
from urllib.request import Request, urlopen
from xml.etree import ElementTree

from PIL import Image, ImageDraw, ImageOps


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
WIDTH, HEIGHT, SCALE = 416, 190, 2
FRAMES, FRAME_MS = 360, 140  # 50.4 s loop: whole revolutions for Kepler speeds, calm 140 ms frames
CENTER = (208, 98)
BACKGROUND = (11, 17, 34)  # #0b1122, the record rack's background
FRAME_LINE = (44, 53, 85)  # #2c3555, the record rack's frame line
FONT = {
    "A": "010/101/111/101/101", "B": "110/101/110/101/110",
    "C": "011/100/100/100/011", "D": "110/101/101/101/110",
    "E": "111/100/110/100/111", "F": "111/100/110/100/100",
    "G": "011/100/101/101/011", "H": "101/101/111/101/101",
    "I": "111/010/010/010/111", "J": "001/001/001/101/010",
    "K": "101/101/110/101/101", "L": "100/100/100/100/111",
    "M": "101/111/111/101/101", "N": "101/111/111/111/101",
    "O": "010/101/101/101/010", "P": "110/101/110/100/100",
    "Q": "010/101/101/111/011", "R": "110/101/110/101/101",
    "S": "011/100/010/001/110", "T": "111/010/010/010/010",
    "U": "101/101/101/101/111", "V": "101/101/101/101/010",
    "W": "101/101/111/111/101", "X": "101/101/010/101/101",
    "Y": "101/101/010/010/010", "Z": "111/001/010/100/111",
    "/": "001/001/010/100/100", ".": "000/000/000/000/010",
    "-": "000/000/111/000/000", " ": "000/000/000/000/000",
}
# Orbit groups: legend label, label colour, orbit-ring tint. Colours come from the record rack.
GROUPS = {
    "ai": ("AI / ML", (22, 190, 206), (24, 56, 72)),
    "app": ("APPS", (157, 130, 240), (46, 40, 84)),
}

# Physics. All orbits share one plane, tilted toward the viewer, so every ellipse has the
# same ry/rx ratio. Speeds follow Kepler's third law (T^2 is proportional to a^3). A planet
# making n whole revolutions per loop (whole, so the GIF loops seamlessly) sits at
# a = OUTER_RX * n^(-2/3), where the outermost planet makes one revolution per loop.
# Inner planets therefore move faster, both in angle and in pixels per frame.
TILT = 0.36  # ry / rx: the sine of a viewing elevation of about 21 degrees
TILT_DEPTH = math.sqrt(1 - TILT * TILT)
OUTER_RX = 186


def kepler_rx(revolutions: float) -> float:
    return OUTER_RX * revolutions ** (-2 / 3)


# name, group, look, revolutions per loop, radius in source pixels, starting angle.
# Each tool is drawn as the real planet in the same position from the sun: the AI/ML tools
# are the four rocky planets inside the asteroid belt, the app frameworks the giants outside it.
# Sizes are not to scale. These are creative stack symbols, not usage percentages or metrics.
WORLDS = [
    ("PYTHON", "ai", "mercury", 10, 3, 0.45),
    ("PYTORCH", "ai", "venus", 7, 4, 3.10),
    ("OPENCV", "ai", "earth", 5, 4, 5.30),
    ("MEDIAPIPE", "ai", "mars", 4, 3, 1.70),
    ("FASTAPI", "app", "jupiter", 3, 7, 5.65),
    ("NEXT.JS", "app", "saturn", 2, 6, 2.40),
    ("LIVEKIT", "app", "uranus", 1, 5, 4.20),
]
# The belt sits between Mars and Jupiter. Each rock also obeys Kepler: rocks inside the
# belt's middle make 4 revolutions per loop and rocks outside it make 3, so the belt shears.
BELT_RX = 80.5

# Four shades per surface, from night side to sunlit highlight. The night shade stays
# above the background so a planet's dark side is still visible.
SURFACES = {
    "rock": ((70, 66, 70), (124, 118, 116), (170, 162, 154), (212, 206, 196)),
    "venus": ((96, 82, 58), (170, 146, 98), (222, 200, 146), (246, 230, 188)),
    "ocean": ((24, 42, 88), (38, 82, 166), (64, 130, 222), (128, 184, 250)),
    "mars": ((86, 42, 34), (148, 68, 46), (204, 102, 64), (238, 148, 102)),
    "cream": ((104, 92, 76), (186, 166, 132), (230, 212, 178), (250, 238, 212)),
    "tan": ((96, 74, 56), (166, 124, 88), (212, 166, 118), (238, 198, 150)),
    "brown": ((76, 54, 42), (136, 90, 62), (184, 122, 82), (214, 158, 110)),
    "spot": ((104, 48, 40), (168, 74, 56), (212, 102, 74), (240, 138, 102)),
    "saturn": ((108, 94, 66), (182, 160, 110), (226, 204, 148), (246, 230, 184)),
    "uranus": ((50, 96, 108), (96, 166, 180), (146, 212, 222), (194, 240, 246)),
}
# Rotations per loop, for planets whose surface features visibly turn.
SPIN = {"mercury": 0, "venus": 0, "earth": 0, "mars": 0, "jupiter": 12, "saturn": 10, "uranus": 0}
# Dotted moons: distance from the planet, orbits per loop, colour, dot size.
MOONS = {
    "earth": ((7, 15, (204, 208, 220), 2),),
    "jupiter": ((10, 24, (238, 222, 168), 1), (12, 12, (216, 208, 192), 1),
                (14, 6, (192, 178, 160), 1), (17, 3, (164, 154, 144), 1)),  # Io, Europa, Ganymede, Callisto
    "saturn": ((15, 4, (228, 198, 132), 1),),  # Titan
}
LEGEND_CHIP = {"mercury": "rock", "venus": "venus", "earth": "ocean", "mars": "mars",
               "jupiter": "tan", "saturn": "saturn", "uranus": "uranus"}

ICON_URLS = {
    "stack-ai.svg": "https://skillicons.dev/icons?i=python,pytorch,opencv,sklearn&perline=4",
    "stack-backend.svg": "https://skillicons.dev/icons?i=fastapi,flask,nodejs,sqlite,supabase,mongodb&perline=6",
    "stack-frontend.svg": "https://skillicons.dev/icons?i=ts,js,react,nextjs,docker,git&perline=6",
}


def text(draw: ImageDraw.ImageDraw, value: str, x: int, y: int, color, scale: int = 1) -> None:
    for char in value.upper():
        for row, pixels in enumerate(FONT[char].split("/")):
            for column, pixel in enumerate(pixels):
                if pixel == "1":
                    left, top = x + column * scale, y + row * scale
                    draw.rectangle((left, top, left + scale - 1, top + scale - 1), fill=color)
        x += 4 * scale


# The four small rocky planets are only a few pixels across, so they stay plain: one colour,
# a soft shadow and a highlight. Surface detail is kept for the giants, where it shows.
PLAIN = {"mercury": "rock", "venus": "venus", "earth": "ocean", "mars": "mars"}


def plain_body(draw: ImageDraw.ImageDraw, look: str, x: int, y: int, r: int) -> None:
    _night, shadow, base, light = SURFACES[PLAIN[look]]
    draw.ellipse((x - r - 1, y - r - 1, x + r + 1, y + r + 1), fill=(8, 12, 26))
    draw.ellipse((x - r, y - r, x + r, y + r), fill=shadow)
    draw.ellipse((x - r, y - r, x + r - 1, y + r - 1), fill=base)
    draw.point((x - 1, y - r + 1), fill=light)


def surface(look: str, u: float, v: float, w: float, spin: float):
    """Surface shades and a darkening step for one point (u right, v down, w toward viewer)."""
    lon = math.atan2(u, w) + spin
    if look == "jupiter":
        if abs(v - .32) < .2 and abs(math.atan2(math.sin(lon), math.cos(lon))) < .45:
            return SURFACES["spot"], 0
        bands = ("tan", "cream", "brown", "cream", "tan", "cream", "brown")
        return SURFACES[bands[max(0, min(6, int((v + 1) / 2 * 7)))]], 0
    if look == "saturn":
        return SURFACES["saturn"], 1 if -.3 < v < -.1 or .25 < v < .38 else 0
    return SURFACES["uranus"], 1 if abs(v) < .12 else 0


def body(draw: ImageDraw.ImageDraw, look: str, x: int, y: int, r: int, light, spin: float) -> None:
    """A lit pixel sphere for the giants: the hemisphere facing the sun is brighter."""
    lx, ly, lz = light
    for py in range(-r, r + 1):
        for px in range(-r, r + 1):
            if px * px + py * py > r * r + r:
                continue
            u, v = px / (r + .5), py / (r + .5)
            w = math.sqrt(max(0.0, 1 - u * u - v * v))
            lit = u * lx + v * ly + w * lz
            level = 1 if lit < .3 else 2 if lit < .75 else 3
            shades, darker = surface(look, u, v, w, spin)
            draw.point((x + px, y + py), fill=shades[max(1, level - darker)])


def saturn_ring(draw: ImageDraw.ImageDraw, x: int, y: int, r: int, front: bool) -> None:
    # Two bright bands with a dark gap between them, like the Cassini division.
    for scale, color in ((2.1, (150, 136, 104)), (1.8, (206, 190, 146)), (1.55, (176, 160, 120))):
        rx, ry = r * scale, r * scale * .34
        bbox = (round(x - rx), round(y - ry), round(x + rx), round(y + ry))
        draw.arc(bbox, 0, 180, fill=color) if front else draw.arc(bbox, 180, 360, fill=color)


BAYER4 = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))
_NEBULA: list = []


def nebula(draw: ImageDraw.ImageDraw) -> None:
    """Faint violet and pink haze in two corners, echoing the dark-mode banner.

    A soft falloff with gentle low-frequency wobble, ordered-dithered into two shades
    just above the background, so it reads as haze rather than texture. Static, so it is
    computed once and adds nothing to frame-to-frame change.
    """
    if not _NEBULA:
        for (cx, cy, rx, ry, faint, glow) in ((70, 50, 96, 30, (17, 21, 44), (23, 24, 54)),
                                              (352, 150, 100, 28, (19, 20, 43), (27, 23, 54))):
            for y in range(max(21, cy - ry), min(HEIGHT - 17, cy + ry)):
                for x in range(max(1, cx - rx), min(WIDTH - 1, cx + rx)):
                    d = math.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2)
                    wobble = .18 * math.sin(x * .045 + y * .11) + .12 * math.cos(x * .021 - y * .07)
                    level = max(0, 1 - d + wobble) * 16
                    threshold = BAYER4[y % 4][x % 4]
                    if level > threshold + 6:
                        _NEBULA.append((x, y, glow))
                    elif level > threshold:
                        _NEBULA.append((x, y, faint))
    for x, y, color in _NEBULA:
        draw.point((x, y), fill=color)


def scene(logo: Image.Image, frame: int) -> Image.Image:
    phase = (frame % FRAMES) / FRAMES
    image = Image.new("RGB", (WIDTH, HEIGHT), BACKGROUND)
    draw = ImageDraw.Draw(image)
    nebula(draw)

    # Quiet, fixed star field: brightness varies without shuffling the pixels.
    randomizer = random.Random(73)
    for index in range(100):
        x, y = randomizer.randrange(10, WIDTH - 10), randomizer.randrange(25, HEIGHT - 20)
        brightness = (math.sin(phase * math.tau * (1 + index % 3) * 2 + index * 1.71) + 1) / 2
        color = (45, 58, 96) if brightness < .75 else (117, 130, 173)
        draw.point((x, y), fill=color)
        if index % 19 == 0:
            draw.line((x - 1, y, x + 1, y), fill=color)
            draw.line((x, y - 1, x, y + 1), fill=color)

    cx, cy = CENTER
    for _, group, _look, revolutions, *_ in WORLDS:
        rx = kepler_rx(revolutions)
        draw.ellipse((round(cx - rx), round(cy - rx * TILT), round(cx + rx), round(cy + rx * TILT)), outline=GROUPS[group][2])

    belt_random = random.Random(11)
    for index in range(56):
        jitter = belt_random.uniform(-.06, .06)
        rx = BELT_RX * (1 + belt_random.uniform(-.025, .025))
        revolutions = 4 if rx < BELT_RX else 3
        angle = index * math.tau / 56 + jitter + phase * math.tau * revolutions
        color = belt_random.choice(((54, 55, 82), (88, 90, 124)))
        x, y = round(cx + rx * math.cos(angle)), round(cy + rx * TILT * math.sin(angle))
        if index % 3 == 0:
            draw.polygon(((x - 2, y), (x - 1, y - 1), (x + 1, y - 1), (x + 2, y), (x + 1, y + 1), (x - 1, y + 1)), fill=color)
            draw.point((x, y - 1), fill=(88, 90, 124))
        elif index % 3 == 1:
            draw.line((x, y, x + 1, y), fill=color)
        else:
            draw.point((x, y), fill=color)

    # A comet crosses once per loop, entering and leaving beyond the frame.
    if .30 < phase < .46:
        travel = (phase - .30) / .16
        x, y = round(-18 + travel * (WIDTH + 36)), round(31 + travel * 17)
        trail_length = round(17 * min(1, travel / .15, (1 - travel) / .15))
        for step in range(trail_length, -1, -1):
            draw.point((x - step, y - step // 4), fill=(60 + (17 - step) * 8, 90 + (17 - step) * 7, 133 + (17 - step) * 5))
        # A gently breathing four-point glare, with sixteen whole cycles per loop.
        twinkle = (math.sin(phase * math.tau * 16) + 1) / 2
        arm = 2 + round(twinkle * 2)
        draw.line((x - arm - 1, y, x + arm + 1, y), fill=(84, 109, 148))
        draw.line((x, y - arm - 1, x, y + arm + 1), fill=(84, 109, 148))
        draw.polygon(((x, y - arm), (x + 1, y - 1), (x + arm, y), (x + 1, y + 1),
                      (x, y + arm), (x - 1, y + 1), (x - arm, y), (x - 1, y - 1)), fill=(255, 245, 205))
        draw.point((x, y), fill=(255, 255, 241))

    # Place each planet on its Kepler orbit. Far-half planets pass behind the sun.
    far, near = [], []
    for index, (_, _group, look, revolutions, radius, offset) in enumerate(WORLDS):
        rx = kepler_rx(revolutions)
        angle = phase * math.tau * revolutions + offset
        depth = math.sin(angle)
        if depth > .6:
            radius += 1
        elif depth < -.6:
            radius = max(2, radius - 1)
        x, y = round(cx + rx * math.cos(angle)), round(cy + rx * TILT * depth)
        # Unit vector from the planet toward the sun, in screen space (y down, z toward viewer).
        light = (-math.cos(angle), -depth * TILT, -depth * TILT_DEPTH)
        (far if depth < 0 else near).append((y, index, x, look, radius, light))

    def paint(bodies):
        for y, _index, x, look, radius, light in sorted(bodies):
            spin = phase * math.tau * SPIN[look]
            moons = []
            for number, (distance, cycles, color, size) in enumerate(MOONS.get(look, ())):
                moon_angle = phase * math.tau * cycles + number * 1.7
                mx = round(x + distance * math.cos(moon_angle))
                my = round(y + distance * TILT * math.sin(moon_angle))
                moons.append((math.sin(moon_angle) < 0, mx, my, color, size))
            for behind, mx, my, color, size in moons:
                if behind:
                    draw.rectangle((mx, my, mx + size - 1, my + size - 1), fill=tuple(c * 3 // 4 for c in color))
            if look == "saturn":
                saturn_ring(draw, x, y, radius, front=False)
            if look in PLAIN:
                plain_body(draw, look, x, y, radius)
            else:
                body(draw, look, x, y, radius, light, spin)
            if look == "saturn":
                saturn_ring(draw, x, y, radius, front=True)
            for behind, mx, my, color, size in moons:
                if not behind:
                    draw.rectangle((mx, my, mx + size - 1, my + size - 1), fill=color)

    paint(far)

    # A filled star with convection and a soft circular corona. No pointed rays
    # or orbiting sparks: the CH mark sits on the sun rather than in a black hole.
    pulse = (math.sin(phase * math.tau * 12) + 1) / 2
    for radius, base in ((28, (20, 21, 38)), (25, (35, 27, 38)), (23, (61, 35, 31)), (21, (125, 60, 31))):
        color = tuple(round(channel + pulse * (8 if index == 0 else 3)) for index, channel in enumerate(base))
        draw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=color)
    sun_colors = [(211, 98, 36), (238, 139, 48), (252, 179, 70), (255, 208, 105), (255, 226, 146)]
    for dy in range(-19, 20):
        for dx in range(-19, 20):
            if dx * dx + dy * dy <= 19 * 19:
                radial = 1 - math.sqrt(dx * dx + dy * dy) / 19
                convection = math.sin(dx * .52 + phase * math.tau * 8) * math.cos(dy * .65 - phase * math.tau * 12)
                level = max(0, min(4, round(1 + radial * 2 + convection * .85)))
                draw.point((cx + dx, cy + dy), fill=sun_colors[level])
    image.paste((137, 61, 28), (cx - 13, cy - 13), logo)
    image.paste((255, 245, 205), (cx - 14, cy - 14), logo)

    paint(near)

    # Terminal-inspired frame and a fixed, readable legend grouped like the orbits.
    draw.rounded_rectangle((0, 0, WIDTH - 1, HEIGHT - 1), radius=5, outline=FRAME_LINE)
    draw.line((1, 19, WIDTH - 2, 19), fill=(30, 38, 66))
    for x, color in ((11, (240, 120, 140)), (19, (242, 165, 65)), (27, (22, 190, 206))):
        draw.rectangle((x, 8, x + 3, 11), fill=color)
    text(draw, "ELECTRIFIEDCHAN / DEV UNIVERSE", 41, 7, (190, 200, 230))
    draw.line((12, 175, WIDTH - 13, 175), fill=(30, 38, 66))
    runs = []
    for key in ("ai", "app"):
        label, label_color, _ring = GROUPS[key]
        items = [(name, SURFACES[LEGEND_CHIP[look]][2]) for name, group, look, *_ in WORLDS if group == key]
        runs.append((label, label_color, items))
    widths = [len(label) * 4 + 7 + sum(7 + len(name) * 4 + 9 for name, _ in items) - 9 for label, _, items in runs]
    x = (WIDTH - (sum(widths) + 16)) // 2
    for (label, label_color, items), width in zip(runs, widths):
        text(draw, label, x, 181, label_color)
        x += len(label) * 4 + 7
        for name, color in items:
            draw.rectangle((x, 181, x + 3, 184), fill=color)
            text(draw, name, x + 7, 181, (160, 172, 205))
            x += 7 + len(name) * 4 + 9
        x += 16 - 9

    return image.resize((WIDTH * SCALE, HEIGHT * SCALE), Image.Resampling.NEAREST)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh-icons", action="store_true")
    args = parser.parse_args()
    ASSETS.mkdir(exist_ok=True)
    source = ASSETS / "avatar-source.png"
    if not source.exists():
        parser.error("Missing assets/avatar-source.png; restore the checked-in source avatar.")
    with Image.open(source) as avatar:
        logo = ImageOps.fit(avatar.convert("L"), (28, 28), method=Image.Resampling.LANCZOS)
        logo = logo.point(lambda value: 255 if value > 155 else 0)
        # Remove disconnected decorative specks, retaining the main CH strokes.
        remaining = {(x, y) for y in range(28) for x in range(28) if logo.getpixel((x, y))}
        while remaining:
            pending = [remaining.pop()]
            component = set(pending)
            while pending:
                x, y = pending.pop()
                for neighbor in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                    if neighbor in remaining:
                        remaining.remove(neighbor)
                        component.add(neighbor)
                        pending.append(neighbor)
            if len(component) < 7:
                for point in component:
                    logo.putpixel(point, 0)

    frames = [scene(logo, frame) for frame in range(FRAMES)]
    sample = Image.new("RGB", (WIDTH * SCALE * 4, HEIGHT * SCALE))
    for index in range(4):
        sample.paste(frames[index * (FRAMES // 4)], (index * WIDTH * SCALE, 0))
    palette = sample.quantize(colors=128, method=Image.Quantize.MEDIANCUT)
    indexed = [frame.quantize(palette=palette, dither=Image.Dither.NONE) for frame in frames]
    output = ASSETS / "solar-system.gif"
    indexed[0].save(output, save_all=True, append_images=indexed[1:], duration=FRAME_MS,
                    loop=0, disposal=1, optimize=True)
    frames[0].save(ASSETS / "solar-system-static.png", optimize=True)
    print(f"Solar system: {WIDTH * SCALE}x{HEIGHT * SCALE}, {FRAMES} frames, {FRAMES * FRAME_MS / 1000:g}s loop, {output.stat().st_size / 1024:.0f} KiB")

    for name, url in ICON_URLS.items():
        output = ASSETS / name
        if args.refresh_icons or not output.exists():
            request = Request(url, headers={"User-Agent": "electrifiedchan-profile-assets"})
            with urlopen(request, timeout=30) as response:
                svg = response.read()
            svg = b"\n".join(line.rstrip() for line in svg.splitlines()).strip() + b"\n"
            if ElementTree.fromstring(svg).tag != "{http://www.w3.org/2000/svg}svg":
                raise ValueError(f"Expected an SVG for {name}")
            output.write_bytes(svg)
        print(f"Tech icons: {name}")


if __name__ == "__main__":
    main()
