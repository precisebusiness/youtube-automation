"""1280x720 thumbnail from episode.json: 2-4 big words + a mark, in the episode's palette and layout.

Usage: python engine/thumbnail.py <episode_dir>   -> build/thumbnail.png
episode.json needs "thumb_text" (2-4 words; NOT the full title) and optionally "thumb_mark" (one short
token such as "?", "vs", "$", "AI").
"""
import json, os, sys
import cairocffi as cairo

W, H = 1280, 720


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def main(ep_dir):
    ep = json.load(open(os.path.join(ep_dir, "episode.json")))
    ch = json.load(open(os.path.join(ep_dir, "..", "..", "channel.json")))
    c = dict(ch["theme"]["colors"])
    c.update((ep.get("style") or {}).get("palette", {}))
    layout = (ep.get("style") or {}).get("title_layout", "center")
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    cr = cairo.Context(s)
    cr.set_source_rgb(*rgb(c["bg"])); cr.paint()
    font = ch["theme"].get("font", "Inter")
    words = ep.get("thumb_text", ep["title"]).upper().split()
    mark = ep.get("thumb_mark", "?")
    if layout == "split":
        cr.set_source_rgb(*rgb(c["accent"])); cr.rectangle(0, 0, W * 0.38, H); cr.fill()
        mx, tx, tw, color_mark = W * 0.19, W * 0.43, W * 0.54, c["bg"]
    else:
        mx, tx, tw, color_mark = W * 0.835, 70, W * 0.58, c["accent"]
    cr.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ms = 380
    cr.set_font_size(ms)
    while cr.text_extents(mark)[4] > W * 0.30 and ms > 80:
        ms -= 10; cr.set_font_size(ms)
    e = cr.text_extents(mark)
    cr.move_to(mx - e[4] / 2, H / 2 + e[3] / 2 - 20)
    cr.set_source_rgb(*rgb(color_mark)); cr.show_text(mark)
    # biggest size that fits the words in <= 3 lines
    size = 150
    while size > 60:
        cr.set_font_size(size)
        lines, cur = [], ""
        for w in words:
            t = (cur + " " + w).strip()
            if cr.text_extents(t)[4] > tw and cur:
                lines.append(cur); cur = w
            else:
                cur = t
        lines.append(cur)
        if len(lines) <= 3 and all(cr.text_extents(l)[4] <= tw for l in lines):
            break
        size -= 6
    y = H / 2 - (len(lines) - 1) * size * 0.55 + size * 0.35
    for i, l in enumerate(lines):
        cr.move_to(tx + 6, y + i * size * 1.1 + 6); cr.set_source_rgba(0, 0, 0, 0.25); cr.show_text(l)
        cr.new_path(); cr.move_to(tx, y + i * size * 1.1); cr.text_path(l)
        cr.set_source_rgb(*rgb(c["accent"] if i == len(lines) - 1 else c["fg"])); cr.fill()
    cr.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    cr.set_font_size(30); cr.set_source_rgb(*rgb(c["muted"]))
    cr.move_to(tx, H - 50); cr.show_text(ch["display_name"])
    out = os.path.join(ep_dir, "build", "thumbnail.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    s.write_to_png(out)
    print("wrote", out)


if __name__ == "__main__":
    main(sys.argv[1])
