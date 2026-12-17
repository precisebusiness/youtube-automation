"""Finish an AI-generated thumbnail for YouTube: 1280x720 JPEG under 2 MB, optional headline overlay.

Usage:
  python engine/ai_thumbnail.py <in.png> <out.jpg>                         (image already has its text)
  python engine/ai_thumbnail.py <in.png> <out.jpg> --text "WHO HAS THE KEYS?" [--side left|right]

The overlay is for text-free AI backgrounds: heavy condensed caps, white with an accent last line,
thick outline + shadow, in the chosen third. Pick the side the image left empty.
"""
import argparse, io
import cairocffi as cairo
from PIL import Image

W, H = 1280, 720
ACCENT = (1.0, 0.77, 0.24)


def overlay(img, text, side):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    cr = cairo.Context(surf)
    buf = io.BytesIO(); img.save(buf, "PNG"); buf.seek(0)
    bg = cairo.ImageSurface.create_from_png(buf)
    cr.set_source_surface(bg, 0, 0); cr.paint()
    # darken the text third so it always reads
    g = cairo.LinearGradient(0, 0, W, 0)
    if side == "left":
        g.add_color_stop_rgba(0, 0, 0, 0, 0.75); g.add_color_stop_rgba(0.55, 0, 0, 0, 0.0)
    else:
        g.add_color_stop_rgba(0.45, 0, 0, 0, 0.0); g.add_color_stop_rgba(1, 0, 0, 0, 0.75)
    cr.set_source(g); cr.paint()
    words = text.upper().split()
    cr.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    maxw = W * 0.46
    size = 150
    while size > 60:
        cr.set_font_size(size)
        lines, cur = [], ""
        for w in words:
            t = (cur + " " + w).strip()
            if cr.text_extents(t)[4] > maxw and cur:
                lines.append(cur); cur = w
            else:
                cur = t
        lines.append(cur)
        if len(lines) <= 3 and all(cr.text_extents(l)[4] <= maxw for l in lines):
            break
        size -= 6
    x0 = 60 if side == "left" else W - 60 - maxw
    y = H / 2 - (len(lines) - 1) * size * 0.55 + size * 0.35
    for i, l in enumerate(lines):
        yy = y + i * size * 1.08
        cr.new_path(); cr.move_to(x0 + 7, yy + 7); cr.text_path(l)
        cr.set_source_rgba(0, 0, 0, 0.6); cr.fill()
        cr.new_path(); cr.move_to(x0, yy); cr.text_path(l)
        cr.set_line_join(cairo.LINE_JOIN_ROUND); cr.set_line_width(12)
        cr.set_source_rgb(0, 0, 0); cr.stroke_preserve()
        cr.set_source_rgb(*(ACCENT if i == len(lines) - 1 else (1, 1, 1))); cr.fill()
    out = io.BytesIO(); surf.write_to_png(out); out.seek(0)
    return Image.open(out).convert("RGB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("dst")
    ap.add_argument("--text"); ap.add_argument("--side", default="left")
    a = ap.parse_args()
    img = Image.open(a.src).convert("RGB")
    # cover-crop to 16:9 then resize
    r = img.width / img.height
    if r > 16 / 9:
        nw = int(img.height * 16 / 9); img = img.crop(((img.width - nw) // 2, 0, (img.width - nw) // 2 + nw, img.height))
    elif r < 16 / 9:
        nh = int(img.width * 9 / 16); img = img.crop((0, (img.height - nh) // 2, img.width, (img.height - nh) // 2 + nh))
    img = img.resize((W, H), Image.LANCZOS)
    if a.text:
        img = overlay(img, a.text, a.side)
    q = 92
    while True:
        img.save(a.dst, "JPEG", quality=q, optimize=True)
        import os
        if os.path.getsize(a.dst) < 1_900_000 or q <= 60:
            break
        q -= 6
    print("wrote", a.dst, os.path.getsize(a.dst), "bytes")


if __name__ == "__main__":
    main()
