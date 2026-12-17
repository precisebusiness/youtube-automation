"""Pick a format for the next episode that differs from recent ones, so a channel never looks templated.

Usage: python engine/variation.py <channel_dir> <episode_slug>
Prints a JSON object {structure, style} and writes nothing; the run copies it into episode.json
and records it in ledger/topics.json when the video publishes.

Two layers vary:
  structure: how the story is told (the script writer must follow it; see docs/FORMATS.md)
  style:     how it looks (renderer options)
Rules: the structure differs from each of the last 2 episodes; the full style combination differs from
each of the last 6; and at least 3 of the 6 style knobs differ from the immediately previous episode.
"""
import hashlib, itertools, json, os, random, sys

STRUCTURES = [
    "definition-first",   # define, then how it works, then why it matters
    "myth-buster",        # open on a common misconception, correct it, explain
    "analogy-led",        # one extended everyday analogy carries the whole explanation
    "timeline",           # origin -> turning points -> today -> what's next
    "problem-solution",   # a concrete problem a viewer has, then the thing as the answer
    "three-things",       # "3 things you need to know about X"
    "versus",             # explain X by contrasting it with the thing people confuse it with
    "walkthrough",        # follow one concrete example end to end
    "questions",          # answer the 4-5 real follow-up questions people search, in order
]

KNOBS = {
    "title_layout": ["center", "left", "split"],
    "motif": ["orbs", "grid", "bands", "dots", "side"],
    "captions": ["box", "bar", "outline"],
    "transition": ["fade", "slide", "rise", "zoom"],
    "progress": ["bottom", "top", "none"],
    "brand_pos": ["tl", "tr"],
}


def main(ch_dir, slug):
    ch = json.load(open(os.path.join(ch_dir, "channel.json")))
    led = json.load(open(os.path.join(ch_dir, "ledger", "topics.json")))
    recent = [p.get("format", {}) for p in led.get("published", [])][-6:]
    rng = random.Random(int(hashlib.sha256(slug.encode()).hexdigest(), 16))

    avoid_struct = {r.get("structure") for r in recent[-2:]}
    structs = [s for s in STRUCTURES if s not in avoid_struct]
    structure = rng.choice(structs)

    recent_styles = [tuple(sorted((r.get("style") or {}).items())) for r in recent]
    prev = (recent[-1].get("style") if recent else {}) or {}
    combos = [dict(zip(KNOBS, c)) for c in itertools.product(*KNOBS.values())]
    rng.shuffle(combos)
    style = None
    for c in combos:
        key = tuple(sorted(c.items()))
        if key in recent_styles:
            continue
        if prev and sum(c[k] != prev.get(k) for k in KNOBS) < 3:
            continue
        style = c
        break
    style = style or combos[0]

    pals = ch["theme"].get("palette_variants", [])
    if pals:
        last_pal = prev.get("palette_index")
        choices = [i for i in range(len(pals)) if i != last_pal] or [0]
        i = rng.choice(choices)
        style["palette_index"] = i
        style["palette"] = pals[i]
    print(json.dumps({"structure": structure, "style": style}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
