#!/usr/bin/env python3
"""Build the profile SVGs in assets/ (dark and light) from data/languages.json.

  python3 scripts/build.py            rebuild the SVGs from the saved counts
  python3 scripts/build.py --refresh  re-count languages with the `gh` CLI first
  python3 scripts/build.py --preview DIR   also write the pages the checks and screenshots run on

The look is lovespark.love's basalt (GitHub dark) and cream (GitHub light): charcoal glyph ink on stone or
paper. The name and the card titles are Cinzel set in hatching strokes, over the site's glyph field
(scripts/glyphs.py). Bars are tallies of the same strokes. No pills, no gradients, no boxes inside boxes.

Only totals are saved (language -> number of repos); no repo names. The SVGs use CSS animation only, no
script and no outside requests, and are still under prefers-reduced-motion. All display lettering is drawn
as strokes, and every label has a fixed textLength, so the layout is the same whatever fonts the reader has.
Needs Pillow.
"""
import datetime
import json
import random
import subprocess
import sys
from collections import Counter
from html import escape
from pathlib import Path
from xml.etree import ElementTree

import glyphs

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "languages.json"
W, PAD = 600, 32
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"
THEMES = {   # lovespark.love tokens: basalt (--bs-*) for GitHub dark, cream / parchment (--pc-*) for GitHub light
    "dark": dict(bg="#16171a", edge="#2a2c31", ink="#ece3cc", text="#e6dfcf", muted="#9aa0a8", hot="#f4c46a",
                 accent="#d9a23b", rule="#d9a23b", rule_a=.26, field="#e6d6ad", field_a=.2, rx=6),
    "light": dict(bg="#ece3cc", edge="#b9a77c", ink="#232220", text="#232220", muted="#4b463b", hot="#8a5a24",
                  accent="#7a1f1a", rule="#7a4b1e", rule_a=.34, field="#5e3a24", field_a=.2, rx=2),
}
WIDTHS = {"t": .75, "h": 1.25}              # stroke widths of the thin and heavy glyphs
BARS = 9                                    # languages drawn as tallies
ALSO = ["C", "C++", "Go", "GDScript", "TeX"]  # named under them
STACK = [
    ("browser extensions", ["Manifest V3", "vanilla JS", "WebExtensions"]),
    ("native apps", ["Swift", "SwiftUI", "Expo"]),
    ("agents / ai", ["Claude Code", "MCP", "LangGraph", "local models"]),
    ("creative", ["Manim", "Blender", "Godot", "p5.js"]),
]
CH = 9.6                                    # width of one 16 px label character


def refresh():
    out = subprocess.run(["gh", "repo", "list", "--limit", "1000", "--source", "--json", "languages"],
                         check=True, capture_output=True, text=True).stdout
    repos = json.loads(out)
    n = Counter(l["node"]["name"] for r in repos for l in r["languages"])
    DATA.write_text(json.dumps({"date": datetime.date.today().isoformat(), "repos": len(repos),
                                "languages": dict(n.most_common())}, indent=1) + "\n")


def text(x, y, s, size, fill, weight=400, cls="", anchor="start"):
    """A label whose width is fixed at 0.6 em per character."""
    return (f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" '
            f'textLength="{len(s) * size * 0.6:.1f}" lengthAdjust="spacingAndGlyphs"'
            f'{f" class={chr(34)}{cls}{chr(34)}" if cls else ""}>{escape(s)}</text>')


def svg(uid, h, t, css, body, label):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" id="{uid}" viewBox="0 0 {W} {h}" width="{W}" height="{h}" role="img" aria-label="{escape(label)}" font-family="{FONT}">
<title>{escape(label)}</title>
<style>
{css}
@media (prefers-reduced-motion: reduce) {{ #{uid} * {{ animation: none !important; }} }}
</style>
<rect x=".5" y=".5" width="{W - 1}" height="{h - 1}" rx="{t['rx']}" fill="{t['bg']}" stroke="{t['edge']}"/>
{body}
</svg>
"""


def ground(uid, t, h, keep_out, gain=1.0, drift=True):
    """The glyph field behind a card. With drift, three fields from different moments of the noise cross-fade,
    so the strands move slowly; under reduced motion only the first shows."""
    layers, n = [], 3 if drift else 1
    for i in range(n):
        ink = glyphs.Ink()
        glyphs.field(ink, W, h, keep_out, t=i * 1.7, gain=gain)
        g = ink.paths(WIDTHS, t["field"], opacity=t["field_a"])
        layers.append(g.replace("<g data-art", f'<g class="fld f{i}" data-art', 1) if drift else g)
    css = "" if not drift else f"""#{uid} .fld {{ animation: {uid}-fld 27s ease-in-out infinite; }}
#{uid} .f1, #{uid} .f2 {{ opacity: 0; }}
#{uid} .f1 {{ animation-delay: -18s; }} #{uid} .f2 {{ animation-delay: -9s; }}
@keyframes {uid}-fld {{ 0%, 100% {{ opacity: 1; }} 33.3%, 66.6% {{ opacity: 0; }} }}"""
    return css, "".join(layers)


def rule(x1, x2, y, t, lozenge=False):
    """A hairline in the theme's ember / sepia; with lozenge, the forge lozenge sits at its middle."""
    if not lozenge:
        return f'<path data-art="1" d="M{x1} {y}H{x2}" stroke="{t["rule"]}" stroke-opacity="{t["rule_a"]}"/>'
    m, r = (x1 + x2) / 2, 4
    return (f'<path data-art="1" d="M{x1} {y}H{m - 12}M{m + 12} {y}H{x2}" stroke="{t["rule"]}" stroke-opacity="{t["rule_a"] + .15}"/>'
            f'<path data-art="1" d="M{m} {y - r}L{m + r} {y}L{m} {y + r}L{m - r} {y}Z" fill="{t["accent"]}"/>')


def title(uid, t, s, y=28, cap=20):
    """A card title: Cinzel in charcoal hatching, dense enough to read at this size."""
    ink = glyphs.Ink()
    left, top, w, h = glyphs.lettering(ink, s.upper(), PAD, y, cap, cell=(1.45, 5.0), weight=900, tracking=3.4, seed=11,
                                       gaps=.02, ramp=(0, 0, 1, 2, 10, 5, 0), tones=(1, 3, 8))
    return [ink.paths({"t": .85, "h": 1.15}, t["ink"])], (PAD, y, w, cap)


def header(theme, t):
    uid = f"header-{theme}"
    name = glyphs.Ink()
    phases, cycle = 14, 11.0
    # JOONA is set large; TYRNINOKSA is spread to the same width beneath it, like an inscription.
    _, y1, w1, h1 = glyphs.lettering(name, "JOONA", W / 2, 40, 78, cell=(3.0, 6.0), tracking=7, seed=7, phases=phases, align="center")
    # The surname is narrower than JOONA and centred, so the J's tail hangs clear to its left.
    cap2 = 32                                                           # at .82 of JOONA's width this leaves ~3.7 units between letters
    _, y2, w2, h2 = glyphs.lettering(name, "TYRNINOKSA", W / 2 + w1 * .045, 40 + 78 + 20, cap2, cell=(2.5, 5.2), width=w1 * .82, seed=3, phases=phases, align="center")
    yr = y2 + cap2 + 30                                                 # the lozenge rule
    line1, line2 = "building things to understand them.", "human curiosity × machine intelligence"
    h = yr + 30 + 26 + 34
    keep = [(W / 2 - w1 / 2 - 6, y1 - 4, w1 + 12, y2 + cap2 - y1 + 10),
            (W / 2 - len(line2) * CH / 2 - 10, yr + 12, len(line2) * CH + 20, 54)]
    fcss, fld = ground(uid, t, h, keep, gain=1.05)
    css = fcss + f"""
#{uid} .nm {{ animation: {uid}-crest {cycle}s linear infinite; }}
@keyframes {uid}-crest {{ 0%, 6%, 100% {{ stroke: {t['ink']}; }} 3% {{ stroke: {t['hot']}; }} }}"""
    body = [
        fld,
        name.paths(WIDTHS, t["ink"], phases, "nm", lambda ph: ph / phases * 3.2 - cycle + 2.5),
        rule(W / 2 - 150, W / 2 + 150, yr, t, lozenge=True),
        text(W / 2, yr + 30, line1, 16, t["text"], anchor="middle"),
        text(W / 2, yr + 56, line2, 16, t["muted"], anchor="middle"),
    ]
    return svg(uid, round(h), t, css, "\n".join(body), "Joona Tyrninoksa. building things to understand them. human curiosity × machine intelligence")


def languages(theme, t, d):
    uid = f"languages-{theme}"
    rows = list(d["languages"].items())[:BARS]
    top, x0, bw, step, pitch = rows[0][1], 146, 372, 29, 4
    first = 114
    h = first + step * (len(rows) - 1) + 30 + 40
    sub = f"how many of my {d['repos']} repos use each"
    head, tbox = title(uid, t, "languages")
    rng = random.Random(5)
    body, covers = [], []
    for i, (lang, n) in enumerate(rows):
        y = first + i * step
        k = max(2, round(bw / pitch * n / top))                         # strokes in this tally
        bar, track = glyphs.Ink(), glyphs.Ink()
        for j in range(bw // pitch):
            x = x0 + j * pitch + pitch / 2
            if j < k - 1:
                bar.stroke(x, y - 6, y + 6, rng.choice("tth"), glyphs.ALPHAS[rng.choices((0, 1, 2), weights=(1, 3, 5))[0]])
            elif j >= k:
                track.stroke(x, y + 2.5, y + 6, "t", 1)
        tip = x0 + (k - 1) * pitch + pitch / 2
        body += [
            text(PAD, y + 5, lang, 16, t["text"]),
            track.paths(WIDTHS, t["ink"], opacity=.24),
            bar.paths(WIDTHS, t["ink"]),
            f'<path data-art="1" d="M{tip:.1f} {y - 8}V{y + 8}" stroke="{t["accent"]}" stroke-width="1.6"/>',
            # the tally is drawn left to right: a cover in the ground colour shrinks away to the right
            f'<g transform="translate({x0 + bw + 2},{y - 9})"><rect class="cover" style="animation-delay:{i * .09:.2f}s" x="{-bw - 4}" width="{bw + 4}" height="18" fill="{t["bg"]}"/></g>',
            text(W - PAD, y + 5, str(n), 16, t["muted"], anchor="end"),
        ]
    yb = first + step * (len(rows) - 1) + 30
    also = "also  " + " · ".join(ALSO)
    keep = [tbox, (-40, 0, PAD + len(sub) * CH + 40, first), (-40, first - 2, W + 80, h)]   # the field keeps to the top right
    _, fld = ground(uid, t, h, keep, gain=.9, drift=False)
    css = f"""#{uid} .cover {{ transform: scaleX(0); animation: {uid}-draw 1.5s cubic-bezier(.3,.7,.2,1) both; }}
@keyframes {uid}-draw {{ from {{ transform: scaleX(1); }} to {{ transform: scaleX(0); }} }}"""
    body = [fld, *head, text(PAD, 74, sub, 16, t["muted"]), *body, rule(PAD, W - PAD, yb, t), text(PAD, yb + 26, also, 16, t["muted"])]
    label = "Languages by number of repos: " + ", ".join(f"{k} {v}" for k, v in rows) + ". Also " + ", ".join(ALSO) + "."
    return svg(uid, h, t, css, "\n".join(body), label)


def stack(theme, t):
    uid, step, first = f"stack-{theme}", 68, 80
    h = first + step * (len(STACK) - 1) + 26 + 30
    head, tbox = title(uid, t, "stack")
    body = []
    for gi, (group, items) in enumerate(STACK):
        y = first + gi * step
        if gi:
            body.append(rule(PAD, W - PAD, y - 24, t))
        # a three-stroke mark in the accent, then the group; its tools on the line below, split by slashes
        body.append(f'<path data-art="1" d="M{PAD + 1} {y - 11}V{y + 1}M{PAD + 5} {y - 11}V{y + 1}M{PAD + 9} {y - 7}V{y + 1}" stroke="{t["accent"]}" stroke-width="1.25"/>')
        body.append(text(PAD + 20, y, group, 16, t["muted"]))
        x = PAD + 20
        for k, item in enumerate(items):
            if k:
                body.append(text(x + CH, y + 26, "/", 16, t["accent"]))
                x += 3 * CH
            body.append(text(x, y + 26, item, 16, t["text"]))
            x += len(item) * CH
    keep = [tbox, (-40, 0, PAD + 200, first), (-40, first - 8, W + 80, h)]
    _, fld = ground(uid, t, h, keep, gain=.9, drift=False)
    label = "Stack. " + ". ".join(f"{g}: {', '.join(c)}" for g, c in STACK) + "."
    return svg(uid, h, t, "", "\n".join([fld, *head, *body]), label)


if __name__ == "__main__":
    if "--refresh" in sys.argv:
        refresh()
    d = json.loads(DATA.read_text())
    for theme, t in THEMES.items():
        for name, s in (("header", header(theme, t)), ("languages", languages(theme, t, d)), ("stack", stack(theme, t))):
            ElementTree.fromstring(s)   # GitHub shows the SVG as an image, which must be well-formed XML or it is a broken icon
            (ROOT / "assets" / f"{name}-{theme}.svg").write_text(s)
    print("built", len(THEMES) * 3, "svgs from", DATA.name, d["date"], d["repos"], "repos")


def preview(out):
    """Write the pages the checks run on: check.html (every SVG inline, for check_svg_diagrams.py)
    and readme-<theme>.html (the SVGs as images in a GitHub-width column, for screenshots)."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    names = ("header", "languages", "stack")
    page = "<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'><style>body{{margin:0;padding:16px;background:{bg}}}main{{max-width:846px;margin:auto}}svg,img{{display:block;width:100%;height:auto;margin:0 0 16px}}</style><main>{body}</main>"
    inline = "".join((ROOT / "assets" / f"{n}-{th}.svg").read_text() for th in THEMES for n in names)
    (out / "check.html").write_text(page.format(bg="#888", body=inline))
    both = "".join(f'<section style="background:{bg};padding:16px;margin:0 -16px"><main>'
                   + "".join((ROOT / "assets" / f"{n}-{th}.svg").read_text() for n in names) + "</main></section>"
                   for th, bg in (("dark", "#0d1117"), ("light", "#ffffff")))
    (out / "profile-preview.html").write_text(page.format(bg="#0d1117", body="").replace("<main></main>", both))
    for th, bg in (("dark", "#0d1117"), ("light", "#ffffff")):
        imgs = "".join(f'<img src="{(ROOT / "assets" / f"{n}-{th}.svg").as_uri()}">' for n in names)
        (out / f"readme-{th}.html").write_text(page.format(bg=bg, body=imgs))


if "--preview" in sys.argv:
    preview(sys.argv[sys.argv.index("--preview") + 1])
