"""Motion-graphics renderer: episode.json + narration -> 1080p MP4 with burned captions.

Usage: python engine/render.py <episode_dir> [--preview N]   (N = render only first N seconds)
Scene types: title, definition, bullets, steps, compare, stat, outro.
Each scene lasts exactly as long as its narration (build/timing.json from tts.py).
"""
import json, math, os, subprocess, sys
import cairocffi as cairo

W, H, FPS = 1920, 1080, 30


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def ease(x):  # easeOutCubic, clamped
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def prog(t, start, dur=0.5):
    return ease((t - start) / dur)


class Painter:
    def __init__(self, theme, channel_name, style):
        colors = dict(theme["colors"])
        colors.update(style.get("palette", {}))
        self.th = {k: hexrgb(v) for k, v in colors.items()}
        self.font = style.get("font", theme.get("font", "Inter"))
        self.name = channel_name
        self.st = dict(style)
        r, g, b = self.th["bg"]
        if 0.299 * r + 0.587 * g + 0.114 * b > 0.6 and self.st.get("captions") == "outline":
            self.st["captions"] = "box"  # outlined white text reads poorly on light backgrounds

    # ---- primitives -------------------------------------------------
    def col(self, cr, key, a=1.0):
        r, g, b = self.th[key]
        cr.set_source_rgba(r, g, b, a)

    def text(self, cr, s, x, y, size, key="fg", a=1.0, bold=False, align="left", maxw=None):
        cr.select_font_face(self.font, cairo.FONT_SLANT_NORMAL,
                            cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
        cr.set_font_size(size)
        lines = self.wrap(cr, s, maxw) if maxw else [s]
        for i, ln in enumerate(lines):
            w = cr.text_extents(ln)[4]
            xx = x - w / 2 if align == "center" else (x - w if align == "right" else x)
            cr.move_to(xx, y + i * size * 1.25)
            self.col(cr, key, a)
            cr.show_text(ln)
        return len(lines) * size * 1.25

    def wrap(self, cr, s, maxw):
        words, lines, cur = s.split(), [], ""
        for w in words:
            t = (cur + " " + w).strip()
            if cr.text_extents(t)[4] > maxw and cur:
                lines.append(cur)
                cur = w
            else:
                cur = t
        if cur:
            lines.append(cur)
        return lines

    def rrect(self, cr, x, y, w, h, r):
        cr.new_sub_path()
        cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
        cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
        cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
        cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
        cr.close_path()

    # ---- frame chrome -----------------------------------------------
    def background(self, cr, t):
        self.col(cr, "bg")
        cr.paint()
        m = self.st.get("motif", "orbs")
        if m == "orbs":
            for i, (cx, cy, r) in enumerate([(1700, 160, 220), (150, 980, 280)]):
                self.col(cr, "accent" if i == 0 else "accent2", 0.05)
                cr.arc(cx + 30 * math.sin(t * 0.15 + i * 2), cy + 20 * math.cos(t * 0.12 + i), r, 0, 2 * math.pi)
                cr.fill()
        elif m == "grid":
            off = (t * 12) % 80
            self.col(cr, "muted", 0.06)
            cr.set_line_width(1.5)
            for x in range(-80, W + 80, 80):
                cr.move_to(x + off, 0); cr.line_to(x + off, H)
            for y in range(-80, H + 80, 80):
                cr.move_to(0, y + off); cr.line_to(W, y + off)
            cr.stroke()
        elif m == "bands":
            self.col(cr, "accent", 0.05)
            for i in range(4):
                x = -600 + i * 700 + (t * 20) % 700
                cr.move_to(x, H); cr.line_to(x + 250, H); cr.line_to(x + 850, 0); cr.line_to(x + 600, 0)
                cr.close_path(); cr.fill()
        elif m == "dots":
            self.col(cr, "muted", 0.10)
            for gx in range(60, W, 60):
                for gy in range(60, H, 60):
                    r = 2 + 1.2 * math.sin(t * 0.8 + gx * 0.01 + gy * 0.013)
                    cr.arc(gx, gy, max(0.5, r), 0, 2 * math.pi); cr.fill()
        elif m == "side":
            self.col(cr, "card")
            cr.rectangle(0, 0, 90, H); cr.fill()
            self.col(cr, "accent")
            cr.rectangle(0, 0, 12, H * (0.5 + 0.5 * math.sin(t * 0.1))); cr.fill()

    def chrome(self, cr, t, total):
        if self.st.get("brand_pos", "tl") == "tl":
            self.text(cr, self.name, 130 if self.st.get("motif") == "side" else 80, 80, 30, "muted", bold=True)
        else:
            self.text(cr, self.name, W - 80, 80, 30, "muted", bold=True, align="right")
        pb = self.st.get("progress", "bottom")
        if pb == "none":
            return
        y = H - 8 if pb == "bottom" else 0
        self.col(cr, "muted", 0.25); cr.rectangle(0, y, W, 8); cr.fill()
        self.col(cr, "accent"); cr.rectangle(0, y, W * min(1, t / total), 8); cr.fill()

    def caption(self, cr, s, a, frac=0.0):
        if not s:
            return
        cr.select_font_face(self.font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        cr.set_font_size(40)
        # long captions: split into balanced word chunks that each fit 2 lines,
        # then page through them timed by character share
        def chunks(text):
            ls = self.wrap(cr, text, 1500)
            if len(ls) <= 2:
                return [ls]
            ws = text.split()
            half = len(text) / 2.0
            n, cut = 0, 1
            for k, wd in enumerate(ws):
                n += len(wd) + 1
                if n >= half:
                    cut = max(1, k + 1)
                    break
            return chunks(" ".join(ws[:cut])) + chunks(" ".join(ws[cut:]))
        pages = chunks(s)
        lens = [sum(len(l) for l in pg) for pg in pages]
        tot, acc, lines = float(sum(lens)) or 1.0, 0.0, pages[-1]
        for pg, n in zip(pages, lens):
            acc += n / tot
            if frac <= acc:
                lines = pg
                break
        h = len(lines) * 52 + 30
        y0 = H - 60 - h
        cs = self.st.get("captions", "box")
        if cs == "box":
            cr.set_source_rgba(0, 0, 0, 0.55 * a)
            self.rrect(cr, 180, y0, W - 360, h, 18); cr.fill()
        elif cs == "bar":
            self.col(cr, "card", 0.92)
            cr.rectangle(0, y0, W, h); cr.fill()
            self.col(cr, "accent"); cr.rectangle(0, y0, 10, h); cr.fill()
        for i, ln in enumerate(lines):
            w = cr.text_extents(ln)[4]
            x = W / 2 - w / 2
            if cs == "outline":
                cr.new_path(); cr.move_to(x, y0 + 55 + i * 52); cr.text_path(ln)
                cr.set_line_join(cairo.LINE_JOIN_ROUND)
                cr.set_source_rgba(0, 0, 0, 0.9 * a); cr.set_line_width(4); cr.stroke_preserve()
                cr.set_source_rgba(1, 1, 1, a); cr.fill()
                continue
            cr.move_to(x, y0 + 55 + i * 52)
            if cs == "bar":
                self.col(cr, "fg", a)  # bar is drawn in the card colour, which is white on light palettes
            else:
                cr.set_source_rgba(1, 1, 1, a)
            cr.show_text(ln)

    # ---- scenes (t = seconds into scene, d = scene duration) ----------
    def s_title(self, cr, sc, t, d):
        v = self.st.get("title_layout", "center")
        if v == "left":
            p = prog(t, 0.1, 0.6)
            self.col(cr, "accent", p); cr.rectangle(160, 300, 14, 330 * p); cr.fill()
            self.text(cr, sc.get("kicker", "WHAT IS"), 210, 350, 44, "accent", p, True)
            self.text(cr, sc["title"], 210 - 40 * (1 - prog(t, 0.3)), 460, 110, "fg", prog(t, 0.3), True, maxw=1450)
            if sc.get("subtitle"):
                self.text(cr, sc["subtitle"], 210, 700, 42, "muted", prog(t, 0.9), maxw=1300)
            return
        if v == "split":
            p = prog(t, 0.0, 0.7)
            self.col(cr, "accent"); cr.rectangle(0, 0, W * 0.42 * p, H); cr.fill()
            self.text(cr, "?", W * 0.21, 700, 520, "bg", p, True, "center")
            self.text(cr, sc.get("kicker", "WHAT IS"), W * 0.47, 380, 44, "accent", prog(t, 0.4), True)
            self.text(cr, sc["title"], W * 0.47, 490, 92, "fg", prog(t, 0.5), True, maxw=W * 0.48)
            if sc.get("subtitle"):
                self.text(cr, sc["subtitle"], W * 0.47, 760, 38, "muted", prog(t, 1.0), maxw=W * 0.46)
            return
        p = prog(t, 0.1, 0.7)
        self.text(cr, sc.get("kicker", "WHAT IS"), W / 2, 380 - 30 * (1 - p), 48, "accent", p, True, "center")
        q = prog(t, 0.4, 0.8)
        cr.save()
        cr.translate(W / 2, 540)
        cr.scale(0.9 + 0.1 * q, 0.9 + 0.1 * q)
        self.text(cr, sc["title"], 0, 0, 120, "fg", q, True, "center", maxw=1600)
        cr.restore()
        if sc.get("subtitle"):
            self.text(cr, sc["subtitle"], W / 2, 690, 44, "muted", prog(t, 1.0), False, "center", maxw=1400)

    def s_definition(self, cr, sc, t, d):
        p = prog(t, 0.1)
        self.text(cr, sc["term"], 160, 330, 88, "accent", p, True)
        self.col(cr, "card", prog(t, 0.4))
        self.rrect(cr, 160, 400, 1600, 300, 28)
        cr.fill()
        full = sc["definition"]
        n = int(len(full) * min(1, max(0, (t - 0.6) / min(3.0, max(1.2, d * 0.25)))))
        self.text(cr, full[:n], 220, 490, 54, "fg", 1, False, maxw=1480)

    def s_bullets(self, cr, sc, t, d):
        self.text(cr, sc["heading"], 160, 260, 72, "fg", prog(t, 0.1), True, maxw=1600)
        items = sc["items"]
        slot = max(0.8, (d - 1.0) / max(1, len(items)))
        for i, it in enumerate(items):
            p = prog(t, 0.6 + i * slot, 0.5)
            y = 400 + i * 130
            self.col(cr, "accent", p)
            cr.arc(185 - 20 * (1 - p), y - 18, 14, 0, 2 * math.pi)
            cr.fill()
            self.text(cr, it, 230 - 20 * (1 - p), y, 50, "fg", p, False, maxw=1450)

    def s_steps(self, cr, sc, t, d):
        self.text(cr, sc["heading"], W / 2, 250, 68, "fg", prog(t, 0.1), True, "center", maxw=1600)
        steps = sc["items"]
        n = len(steps)
        bw, gap = min(480, (1680 - (n - 1) * 60) / n), 60
        x0 = (W - (n * bw + (n - 1) * gap)) / 2
        slot = max(0.8, (d - 1.0) / n)
        for i, s in enumerate(steps):
            p = prog(t, 0.5 + i * slot, 0.5)
            x = x0 + i * (bw + gap)
            y = 420 + 40 * (1 - p)
            self.col(cr, "card", p)
            self.rrect(cr, x, y, bw, 300, 24)
            cr.fill()
            self.text(cr, str(i + 1), x + 36, y + 80, 64, "accent", p, True)
            self.text(cr, s, x + 36, y + 150, 36, "fg", p, False, maxw=bw - 72)
            if i < n - 1:
                q = prog(t, 0.5 + (i + 1) * slot - 0.2, 0.4)
                self.col(cr, "accent", q)
                cr.set_line_width(6)
                cr.move_to(x + bw + 10, 570)
                cr.line_to(x + bw + 10 + (gap - 20) * q, 570)
                cr.stroke()

    def s_compare(self, cr, sc, t, d):
        self.text(cr, sc["heading"], W / 2, 220, 64, "fg", prog(t, 0.1), True, "center", maxw=1600)
        rows = sc["rows"]
        for c, (lab, key) in enumerate([(sc["left"], "accent"), (sc["right"], "accent2")]):
            x = 180 + c * 820
            p = prog(t, 0.4 + c * 0.3)
            self.col(cr, "card", p)
            self.rrect(cr, x, 290, 740, 520, 28)
            cr.fill()
            self.text(cr, lab, x + 370, 380, 56, key, p, True, "center", maxw=680)
        slot = max(0.7, (d - 1.5) / max(1, len(rows)))
        for i, (l, r) in enumerate(rows):
            p = prog(t, 1.2 + i * slot)
            y = 480 + i * 105
            self.text(cr, l, 230, y, 40, "fg", p, maxw=640)
            self.text(cr, r, 1050, y, 40, "fg", p, maxw=640)

    def s_stat(self, cr, sc, t, d):
        val = float(sc["value"])
        p = prog(t, 0.2, 1.6)
        shown = val * p
        fmt = sc.get("format", "{:,.0f}")
        self.text(cr, sc.get("prefix", "") + fmt.format(shown) + sc.get("suffix", ""), W / 2, 560, 200,
                  "accent", min(1, p * 2), True, "center")
        self.text(cr, sc["label"], W / 2, 680, 50, "fg", prog(t, 0.8), False, "center", maxw=1400)
        if sc.get("source"):
            self.text(cr, "Source: " + sc["source"], W / 2, 845, 28, "muted", prog(t, 1.2), False, "center", maxw=1500)

    def s_outro(self, cr, sc, t, d):
        self.text(cr, sc.get("heading", "Recap"), W / 2, 260, 72, "fg", prog(t, 0.1), True, "center")
        for i, it in enumerate(sc.get("items", [])):
            self.text(cr, "\u2022  " + it, 560, 380 + i * 85, 46, "fg", prog(t, 0.4 + i * 0.5), maxw=1200)
        p = prog(t, max(1.0, d - 3.0))
        self.col(cr, "accent", p)
        self.rrect(cr, W / 2 - 320, 700, 640, 100, 50)
        cr.fill()
        self.text(cr, sc.get("cta", "Subscribe for more"), W / 2, 765, 40, "bg", p, True, "center")


def caption_at(scene_timing, t):
    for c in scene_timing["captions"]:
        if c["start"] - 0.05 <= t <= c["end"] + 0.1:
            span = max(0.01, c["end"] - c["start"])
            return c["text"], max(0.0, min(1.0, (t - c["start"]) / span))
    return "", 0.0


def main(ep_dir, preview=None):
    ep = json.load(open(os.path.join(ep_dir, "episode.json")))
    ch = json.load(open(os.path.join(ep_dir, "..", "..", "channel.json")))
    tm = json.load(open(os.path.join(ep_dir, "build", "timing.json")))
    style = ep.get("style") or {}
    pt = Painter(ch["theme"], ch["display_name"], style)
    total = tm["total"] if not preview else min(tm["total"], preview)
    build = os.path.join(ep_dir, "build")
    # concatenate narration
    lst = os.path.join(build, "audio.txt")
    with open(lst, "w") as f:
        for i in range(len(ep["scenes"])):
            f.write(f"file 'audio/{i:02d}.wav'\n")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
                    os.path.join(build, "narration.wav")], check=True)
    out = os.path.join(build, "video.mp4" if not preview else "preview.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra",
                           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-i", os.path.join(build, "narration.wav"),
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out],
                          stdin=subprocess.PIPE)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    cr = cairo.Context(surf)
    nframes = int(total * FPS)
    si = 0
    for f in range(nframes):
        t = f / FPS
        while si < len(tm["scenes"]) - 1 and t >= tm["scenes"][si + 1]["start"]:
            si += 1
        st = tm["scenes"][si]
        sc = ep["scenes"][si]
        lt, d = t - st["start"], st["duration"]
        pt.background(cr, t)
        fin = ease(lt / 0.4)
        fout = min(1.0, (d - lt) / 0.25)
        tr = style.get("transition", "fade")
        cr.push_group()
        if tr == "slide":
            cr.translate(120 * (1 - fin), 0)
        elif tr == "rise":
            cr.translate(0, 80 * (1 - fin))
        elif tr == "zoom":
            z = 0.94 + 0.06 * fin
            cr.translate(W / 2 * (1 - z), H / 2 * (1 - z)); cr.scale(z, z)
        getattr(pt, "s_" + sc["type"])(cr, sc, lt, d)
        cr.pop_group_to_source()
        cr.paint_with_alpha(max(0.0, min(fin, fout)))
        pt.chrome(cr, t, tm["total"])
        if ep.get("captions", True):
            ctext, cfrac = caption_at(st, lt)
            pt.caption(cr, ctext, 1.0, cfrac)
        surf.flush()
        ff.stdin.write(bytes(surf.get_data()))
        if f % (FPS * 15) == 0:
            print(f"{t:.0f}s / {total:.0f}s", flush=True)
    ff.stdin.close()
    ff.wait()
    print("wrote", out)


if __name__ == "__main__":
    pv = float(sys.argv[sys.argv.index("--preview") + 1]) if "--preview" in sys.argv else None
    main(sys.argv[1], pv)
