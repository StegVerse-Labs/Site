#!/usr/bin/env python3
"""KV Workspace App icons: a vault ring around the KV mark, drawn
deterministically. Full-bleed dark ground (maskable-safe), off-white
letters, one gold ring for the vault seal."""
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "icons")
os.makedirs(OUT, exist_ok=True)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
BG = (13, 17, 23)        # #0d1117, the app ground
PANEL = (22, 27, 34)     # #161b22
FG = (230, 237, 243)     # #e6edf3
GOLD = (227, 179, 65)    # #e3b341


def draw(size, maskable=False):
    img = Image.new("RGB", (size, size), BG)
    d = ImageDraw.Draw(img)
    inset = size * (0.16 if maskable else 0.07)
    ring_w = max(2, int(size * 0.028))
    d.ellipse([inset, inset, size - inset, size - inset],
              outline=GOLD, width=ring_w)
    font = ImageFont.truetype(FONT, int(size * 0.34))
    text = "KV"
    box = d.textbbox((0, 0), text, font=font)
    tw, th = box[2] - box[0], box[3] - box[1]
    d.text(((size - tw) / 2 - box[0], (size - th) / 2 - box[1]),
           text, font=font, fill=FG)
    dot_r = size * 0.035
    cx, cy = size / 2, size * (0.5 if maskable else 0.5)
    return img


draw(512).save(os.path.join(OUT, "icon-512.png"))
draw(192).save(os.path.join(OUT, "icon-192.png"))
draw(512, maskable=True).save(os.path.join(OUT, "icon-maskable-512.png"))
draw(180).save(os.path.join(OUT, "apple-touch-icon.png"))
print("icons written:", sorted(os.listdir(OUT)))
