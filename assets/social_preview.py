"""Render assets/social-preview.png (1280x640) for the architect-loop repo.

Run from anywhere: python assets/social_preview.py
"""

import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "social-preview.png")

W, H = 1280, 640
BG = (13, 17, 23)  # near #0d1117
FG = (230, 237, 243)
MUTED = (139, 148, 158)
PURPLE = (188, 140, 255)  # opus / architect
BLUE = (121, 192, 255)  # sonnet / builder
GREEN = (86, 211, 100)  # haiku / verifier
BOX_BG = (22, 27, 34)
BORDER = (48, 54, 61)

NAME = "architect-loop"
TAGLINE = "Opus decides. Sonnet builds. Haiku verifies. Your bill notices."


def load_font(size, bold=False):
    candidates = ["C:/Windows/Fonts/consola.ttf"]
    if bold:
        candidates.insert(0, "C:/Windows/Fonts/seguisb.ttf")
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def text_w(draw, text, font):
    left, _, right, _ = draw.textbbox((0, 0), text, font=font)
    return right - left


def main():
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    title_font = load_font(84, bold=True)
    tag_font = load_font(28)
    box_font = load_font(26, bold=True)
    sub_font = load_font(20)

    # Title
    tw = text_w(d, NAME, title_font)
    d.text(((W - tw) / 2, 90), NAME, font=title_font, fill=FG)

    # Tagline
    tw = text_w(d, TAGLINE, tag_font)
    d.text(((W - tw) / 2, 220), TAGLINE, font=tag_font, fill=MUTED)

    # Three-box relay diagram
    boxes = [
        ("OPUS", "decides", PURPLE),
        ("SONNET", "builds", BLUE),
        ("HAIKU", "verifies", GREEN),
    ]
    box_w, box_h = 260, 130
    gap = 90
    total = 3 * box_w + 2 * gap
    x0 = (W - total) / 2
    y0 = 360

    for i, (label, role, color) in enumerate(boxes):
        bx = x0 + i * (box_w + gap)
        d.rounded_rectangle(
            [bx, y0, bx + box_w, y0 + box_h],
            radius=14,
            fill=BOX_BG,
            outline=color,
            width=3,
        )
        lw = text_w(d, label, box_font)
        d.text((bx + (box_w - lw) / 2, y0 + 32), label, font=box_font, fill=color)
        rw = text_w(d, role, sub_font)
        d.text((bx + (box_w - rw) / 2, y0 + 74), role, font=sub_font, fill=MUTED)

        # Arrow to the next box
        if i < 2:
            ax0 = bx + box_w + 14
            ax1 = bx + box_w + gap - 14
            ay = y0 + box_h / 2
            d.line([ax0, ay, ax1, ay], fill=BORDER, width=4)
            d.polygon(
                [(ax1, ay), (ax1 - 16, ay - 9), (ax1 - 16, ay + 9)],
                fill=BORDER,
            )

    img.save(OUT)
    print("wrote", OUT, img.size)


if __name__ == "__main__":
    main()
