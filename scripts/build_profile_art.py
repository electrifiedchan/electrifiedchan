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
FRAMES, FRAME_MS = 180, 120
CENTER = (208, 102)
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
# name, group, orbital radii, planet size, palette, revolutions per seamless loop, phase.
# AI/ML tools orbit inside the asteroid belt; app frameworks orbit outside it.
# Every planet is a tool used in a featured project. These are creative stack symbols,
# not usage percentages or live metrics.
WORLDS = [
    ("PYTHON", "ai", 44, 24, 5, ((247, 204, 104), (175, 115, 53), (255, 235, 169)), 3, 0.45),
    ("PYTORCH", "ai", 64, 30, 6, ((238, 96, 62), (150, 48, 40), (255, 170, 130)), 2, 3.10),
    ("OPENCV", "ai", 84, 36, 5, ((120, 214, 120), (48, 120, 78), (196, 250, 180)), 2, 5.30),
    ("MEDIAPIPE", "ai", 104, 42, 6, ((60, 200, 220), (28, 108, 140), (170, 240, 248)), 1, 1.70),
    ("FASTAPI", "app", 144, 53, 6, ((175, 148, 241), (96, 71, 154), (224, 199, 255)), 1, 5.65),
    ("NEXT.JS", "app", 164, 58, 6, ((206, 214, 236), (108, 118, 152), (250, 252, 255)), 1, 2.40),
    ("LIVEKIT", "app", 184, 64, 7, ((240, 120, 150), (150, 60, 96), (255, 190, 210)), 1, 4.20),
]
RINGED, MOONED = "FASTAPI", "LIVEKIT"
BELT = (124, 47)  # between the AI/ML and app orbits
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


def planet(draw: ImageDraw.ImageDraw, x: int, y: int, radius: int, colors, ringed: bool) -> None:
    base, shadow, light = colors
    if ringed:
        draw.ellipse((x - radius - 6, y - 3, x + radius + 6, y + 3), outline=light)
    draw.ellipse((x - radius - 1, y - radius - 1, x + radius + 1, y + radius + 1), fill=(8, 12, 26))
    draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=shadow)
    draw.ellipse((x - radius, y - radius, x + radius - 2, y + radius - 2), fill=base)
    draw.line((x - radius + 2, y - 2, x + radius - 3, y - 2), fill=light)
    draw.point((x - 2, y - radius + 1), fill=light)
    draw.line((x + 1, y + 2, x + radius - 1, y + 2), fill=shadow)
    if ringed:
        draw.arc((x - radius - 6, y - 3, x + radius + 6, y + 3), 0, 180, fill=light)


BAYER4 = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


def nebula(draw: ImageDraw.ImageDraw) -> None:
    """Faint violet and pink haze in two corners, echoing the dark-mode banner.

    A soft falloff with gentle low-frequency wobble, ordered-dithered into two shades
    just above the background, so it reads as haze rather than texture. Static: it adds
    nothing to frame-to-frame change.
    """
    for (cx, cy, rx, ry, faint, glow) in ((70, 50, 96, 30, (17, 21, 44), (23, 24, 54)),
                                          (352, 150, 100, 28, (19, 20, 43), (27, 23, 54))):
        for y in range(max(21, cy - ry), min(HEIGHT - 17, cy + ry)):
            for x in range(max(1, cx - rx), min(WIDTH - 1, cx + rx)):
                d = math.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2)
                wobble = .18 * math.sin(x * .045 + y * .11) + .12 * math.cos(x * .021 - y * .07)
                density = max(0, 1 - d + wobble)
                level = density * 16
                threshold = BAYER4[y % 4][x % 4]
                if level > threshold + 6:
                    draw.point((x, y), fill=glow)
                elif level > threshold:
                    draw.point((x, y), fill=faint)


def scene(logo: Image.Image, frame: int) -> Image.Image:
    phase = (frame % FRAMES) / FRAMES
    image = Image.new("RGB", (WIDTH, HEIGHT), BACKGROUND)
    draw = ImageDraw.Draw(image)
    nebula(draw)

    # Quiet, fixed star field: brightness varies without shuffling the pixels.
    randomizer = random.Random(73)
    for index in range(100):
        x, y = randomizer.randrange(10, WIDTH - 10), randomizer.randrange(25, HEIGHT - 20)
        brightness = (math.sin(phase * math.tau * (1 + index % 3) + index * 1.71) + 1) / 2
        color = (45, 58, 96) if brightness < .75 else (117, 130, 173)
        draw.point((x, y), fill=color)
        if index % 19 == 0:
            draw.line((x - 1, y, x + 1, y), fill=color)
            draw.line((x, y - 1, x, y + 1), fill=color)

    cx, cy = CENTER
    for _, group, rx, ry, *_ in WORLDS:
        draw.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), outline=GROUPS[group][2])

    # The belt separates the AI/ML orbits from the app orbits. Fixed irregularity makes
    # its one-revolution motion visible.
    belt_random = random.Random(11)
    for index in range(48):
        angle = index * math.tau / 48 + belt_random.uniform(-.06, .06) + phase * math.tau
        rx = BELT[0] * (1 + belt_random.uniform(-.04, .04))
        ry = BELT[1] * (1 + belt_random.uniform(-.04, .04))
        color = belt_random.choice(((54, 55, 82), (88, 90, 124)))
        x, y = round(cx + rx * math.cos(angle)), round(cy + ry * math.sin(angle))
        if index % 3 == 0:
            draw.polygon(((x - 2, y), (x - 1, y - 1), (x + 1, y - 1), (x + 2, y), (x + 1, y + 1), (x - 1, y + 1)), fill=color)
            draw.point((x, y - 1), fill=(88, 90, 124))
        elif index % 3 == 1:
            draw.line((x, y, x + 1, y), fill=color)
        else:
            draw.point((x, y), fill=color)

    # Enter and leave beyond the frame; ease the trail in and out at each end.
    if .30 < phase < .62:
        travel = (phase - .30) / .32
        x, y = round(-18 + travel * (WIDTH + 36)), round(31 + travel * 17)
        trail_length = round(17 * min(1, travel / .15, (1 - travel) / .15))
        for step in range(trail_length, -1, -1):
            draw.point((x - step, y - step // 4), fill=(60 + (17 - step) * 8, 90 + (17 - step) * 7, 133 + (17 - step) * 5))
        # A gently breathing four-point glare, with eight whole cycles per loop.
        twinkle = (math.sin(phase * math.tau * 8) + 1) / 2
        arm = 2 + round(twinkle * 2)
        draw.line((x - arm - 1, y, x + arm + 1, y), fill=(84, 109, 148))
        draw.line((x, y - arm - 1, x, y + arm + 1), fill=(84, 109, 148))
        draw.polygon(((x, y - arm), (x + 1, y - 1), (x + arm, y), (x + 1, y + 1),
                      (x, y + arm), (x - 1, y + 1), (x - arm, y), (x - 1, y - 1)), fill=(255, 245, 205))
        draw.point((x, y), fill=(255, 255, 241))

    # Planets on the far half of their orbit pass behind the sun; near-half planets pass in front.
    far, near = [], []
    for name, _group, rx, ry, radius, colors, revolutions, offset in WORLDS:
        angle = phase * math.tau * revolutions + offset
        depth = math.sin(angle)
        if depth > .6:
            radius += 1
        elif depth < -.6:
            radius = max(3, radius - 1)
        if depth < 0:
            base, shadow, light = colors
            light = tuple(round(channel * .85 + background * .15) for channel, background in zip(light, BACKGROUND))
            colors = (base, shadow, light)
        x, y = round(cx + rx * math.cos(angle)), round(cy + ry * math.sin(angle))
        (far if depth < 0 else near).append((y, x, radius, colors, name))

    def paint(bodies):
        for y, x, radius, colors, name in sorted(bodies):
            if name == MOONED:
                # A small moon, six orbits per loop, hidden behind the planet on its far side.
                moon_angle = phase * math.tau * 6
                mx, my = round(x + (radius + 5) * math.cos(moon_angle)), round(y + 3 * math.sin(moon_angle))
                moon_behind = math.sin(moon_angle) < 0
                if moon_behind:
                    draw.rectangle((mx - 1, my - 1, mx, my), fill=(150, 158, 190))
                planet(draw, x, y, radius, colors, False)
                if not moon_behind:
                    draw.rectangle((mx - 1, my - 1, mx, my), fill=(220, 226, 245))
            else:
                planet(draw, x, y, radius, colors, name == RINGED)

    paint(far)

    # A filled star with convection and a soft circular corona. No pointed rays
    # or orbiting sparks: the CH mark sits on the sun rather than in a black hole.
    pulse = (math.sin(phase * math.tau * 6) + 1) / 2
    for radius, base in ((28, (20, 21, 38)), (25, (35, 27, 38)), (23, (61, 35, 31)), (21, (125, 60, 31))):
        color = tuple(round(channel + pulse * (8 if index == 0 else 3)) for index, channel in enumerate(base))
        draw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=color)
    sun_colors = [(211, 98, 36), (238, 139, 48), (252, 179, 70), (255, 208, 105), (255, 226, 146)]
    for dy in range(-19, 20):
        for dx in range(-19, 20):
            if dx * dx + dy * dy <= 19 * 19:
                radial = 1 - math.sqrt(dx * dx + dy * dy) / 19
                convection = math.sin(dx * .52 + phase * math.tau * 4) * math.cos(dy * .65 - phase * math.tau * 6)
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
        items = [(name, colors[0]) for name, group, _rx, _ry, _r, colors, *_ in WORLDS if group == key]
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
