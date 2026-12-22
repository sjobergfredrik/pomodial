# Generates the Playdate launcher art into source/SystemAssets (needs Pillow, macOS Avenir Next).
#
#   card.png               350x155  home-screen card
#   card-highlighted/      350x155  wedge winds up 0 -> 25 min when the card is selected
#   icon.png               32x32    list view icon (transparent outside the housing)
#   launchImage.png        400x240  the game's ready screen, so launching looks instant

import math
import os

from PIL import Image, ImageChops, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "source", "SystemAssets")
AVENIR = "/System/Library/Fonts/Avenir Next.ttc"
HEAVY, DEMI = 8, 2  # face indexes in the .ttc

BLACK, WHITE = 0, 1

# Playdate's 4x4 Bayer dither at 50%, matching gfx.setDitherPattern(0.5, kDitherTypeBayer4x4)
BAYER4 = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def point_at(cx, cy, deg, r):
    a = math.radians(deg)
    return cx + r * math.sin(a), cy - r * math.cos(a)


def wedge_mask(size, cx, cy, face, minutes):
    """1-bit mask of the time-left wedge, clipped to the square face (white = inside)."""
    mask = Image.new("1", size, 0)
    deg = minutes * 6
    if deg <= 0:
        return mask
    d = ImageDraw.Draw(mask)
    if deg >= 360:
        d.rectangle((cx - face, cy - face, cx + face - 1, cy + face - 1), fill=1)
        return mask
    r = face * 2
    arc = [360 - deg] + list(range(math.ceil(360 - deg), 360, 2)) + [360]
    pts = [(cx, cy)] + [point_at(cx, cy, a, r) for a in arc]
    d.polygon(pts, fill=1)
    clip = Image.new("1", size, 0)
    ImageDraw.Draw(clip).rectangle((cx - face, cy - face, cx + face - 1, cy + face - 1), fill=1)
    return ImageChops.logical_and(mask, clip)


def dither(img, mask):
    px, mx = img.load(), mask.load()
    for y in range(img.height):
        for x in range(img.width):
            if mx[x, y] and BAYER4[y % 4][x % 4] < 8:
                px[x, y] = BLACK


def draw_dial(img, cx, cy, housing, face, minutes, gray=True):
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(
        (cx - housing, cy - housing, cx + housing - 1, cy + housing - 1),
        radius=max(4, housing // 6),
        outline=BLACK,
        width=3,
        fill=WHITE,
    )
    mask = wedge_mask(img.size, cx, cy, face, minutes)
    if gray:
        dither(img, mask)
        if 0 < minutes < 60:
            # Crisp edges, like the rim of the disc
            for a in (360 - minutes * 6, 0):
                edge = Image.new("1", img.size, 0)
                ImageDraw.Draw(edge).line(
                    [(cx, cy), point_at(cx, cy, a, face * 2)], fill=1, width=2
                )
                img.paste(
                    BLACK, mask=ImageChops.logical_and(edge, wedge_mask(img.size, cx, cy, face, 60))
                )
    else:
        img.paste(BLACK, mask=mask)
    d.rectangle((cx - face, cy - face, cx + face - 1, cy + face - 1), outline=BLACK, width=2)

    # Five-minute ticks along the face edge, white-outlined so they read on the wedge
    for m in range(0, 60, 5):
        a = math.radians(360 - m * 6)
        dx, dy = math.sin(a), -math.cos(a)
        t = face / max(abs(dx), abs(dy))
        p1 = (cx + (t - 3) * dx, cy + (t - 3) * dy)
        p2 = (cx + (t - (9 if m % 15 == 0 else 6)) * dx, cy + (t - (9 if m % 15 == 0 else 6)) * dy)
        d.line([p1, p2], fill=WHITE, width=4)
        d.line([p1, p2], fill=BLACK, width=2)

    # Center knob
    d.ellipse((cx - 6, cy - 6, cx + 6, cy + 6), fill=WHITE, outline=BLACK, width=2)
    d.ellipse((cx - 2, cy - 2, cx + 2, cy + 2), fill=BLACK)


def text_1bit(img, xy, text, index, size):
    """Draw text crisply in 1-bit: render 4x in grayscale, downsample, threshold."""
    font = ImageFont.truetype(AVENIR, size * 4, index=index)
    left, top, right, bottom = font.getbbox(text)
    big = Image.new("L", (right - left + 8, bottom - top + 8), 0)
    ImageDraw.Draw(big).text((4 - left, 4 - top), text, font=font, fill=255)
    small = big.resize((big.width // 4, big.height // 4), Image.LANCZOS)
    img.paste(
        BLACK, (int(xy[0]), int(xy[1])), small.point(lambda v: 255 if v > 110 else 0).convert("1")
    )
    return small.width, small.height


def card(minutes):
    img = Image.new("1", (350, 155), WHITE)
    draw_dial(img, 78, 78, 60, 50, minutes)
    _, h = text_1bit(img, (158, 38), "Pomodial", HEAVY, 33)
    text_1bit(img, (160, 38 + h + 8), "wind it up.", DEMI, 18)
    text_1bit(img, (160, 38 + h + 32), "watch it drain.", DEMI, 18)
    return img


def icon():
    img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(
        (0, 0, 31, 31), radius=6, fill=(255, 255, 255, 255), outline=(0, 0, 0, 255), width=2
    )
    d.rectangle((5, 5, 26, 26), outline=(0, 0, 0, 255), width=1)
    mask = wedge_mask((32, 32), 16, 16, 11, 25)
    img.paste((0, 0, 0, 255), mask=mask)
    d.ellipse((12, 12, 19, 19), fill=(255, 255, 255, 255), outline=(0, 0, 0, 255), width=1)
    d.point((15, 15), fill=(0, 0, 0, 255))
    d.point((16, 16), fill=(0, 0, 0, 255))
    d.point((15, 16), fill=(0, 0, 0, 255))
    d.point((16, 15), fill=(0, 0, 0, 255))
    return img


def launch_image():
    # The real ready screen (two-tone device screenshot) mapped to pure black and white
    shot = Image.open(os.path.join(ROOT, "docs", "screenshot.png")).convert("L")
    return shot.point(lambda v: 255 if v > 128 else 0).convert("1")


def main():
    os.makedirs(os.path.join(OUT, "card-highlighted"), exist_ok=True)
    card(25).save(os.path.join(OUT, "card.png"))

    # Wind-up animation: 0 -> 25 minutes, easing out, then hold on the final frame
    steps = [0, 2, 5, 9, 13, 17, 20, 22, 24, 25]
    for i, m in enumerate(steps, 1):
        card(m).save(os.path.join(OUT, "card-highlighted", f"{i}.png"))
    with open(os.path.join(OUT, "card-highlighted", "animation.txt"), "w") as f:
        f.write("introFrames = " + ", ".join(f"{i}x2" for i in range(1, len(steps) + 1)) + "\n")
        f.write(f"frames = {len(steps)}\n")

    icon().save(os.path.join(OUT, "icon.png"))
    launch_image().save(os.path.join(OUT, "launchImage.png"))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
