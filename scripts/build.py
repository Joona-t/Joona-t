#!/usr/bin/env python3
"""Build the profile header SVGs in assets/ (dark and light).

  python3 scripts/build.py            rebuild the SVGs
  python3 scripts/build.py --preview DIR   also write the pages the checks and screenshots run on

The look is lovespark.love's basalt (GitHub dark) and cream (GitHub light): charcoal glyph ink on stone or
paper. The name is Cinzel set in hatching strokes, over the site's glyph field (scripts/glyphs.py). No pills,
no gradients, no boxes inside boxes.

The SVGs use CSS animation only, no script and no outside requests, and are still under prefers-reduced-motion.
All display lettering is drawn as strokes, and every label has a fixed textLength, so the layout is the same
whatever fonts the reader has. Needs Pillow.
"""
import sys
from html import escape
from pathlib import Path
from xml.etree import ElementTree

import glyphs

ROOT = Path(__file__).resolve().parent.parent
W = 600
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"
THEMES = {   # lovespark.love tokens: basalt (--bs-*) for GitHub dark, cream / parchment (--pc-*) for GitHub light
    "dark": dict(bg="#16171a", edge="#2a2c31", ink="#ece3cc", text="#e6dfcf", muted="#9aa0a8", hot="#f4c46a",
                 accent="#d9a23b", rule="#d9a23b", rule_a=.26, field="#e6d6ad", field_a=.2, rx=6),
    "light": dict(bg="#ece3cc", edge="#b9a77c", ink="#232220", text="#232220", muted="#4b463b", hot="#8a5a24",
                  accent="#7a1f1a", rule="#7a4b1e", rule_a=.34, field="#5e3a24", field_a=.2, rx=2),
}
WIDTHS = {"t": .75, "h": 1.25}              # stroke widths of the thin and heavy glyphs
CH = 9.6                                    # width of one 16 px label character


def text(x, y, s, size, fill, weight=400, cls="", anchor="start", opacity=None):
    """A label whose width is fixed at 0.6 em per character."""
    op = f' fill-opacity="{opacity}"' if opacity is not None else ""
    return (f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}"{op} text-anchor="{anchor}" '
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


BINARY_PLAINTEXT = "freedom with care"
BINARY_BYTES = [format(ord(ch), "08b") for ch in BINARY_PLAINTEXT]
assert "".join(chr(int(b, 2)) for b in BINARY_BYTES) == BINARY_PLAINTEXT
BINARY_ROW1 = " ".join(BINARY_BYTES[:8])   # "freedom "
BINARY_ROW2 = " ".join(BINARY_BYTES[8:])   # "with care"


def header(theme, t):
    uid = f"header-{theme}"
    name = glyphs.Ink()
    phases, cycle = 14, 11.0
    # Two-line monumental Cinzel charcoal inscription: BEYOND A VEIL over A PATH IS FORGED.
    cap1, cap2 = 36, 27
    y1 = 44
    _, y1, w1, _ = glyphs.lettering(
        name, "BEYOND A VEIL", W / 2, y1, cap1,
        cell=(2.4, 4.8), tracking=2.5, seed=7, phases=phases, gaps=.03,
        align="center", ramp=(1, 2, 3, 5, 10, 9, 6), tones=(2, 5, 6),
    )
    y2 = y1 + cap1 + 22
    _, y2, w2, _ = glyphs.lettering(
        name, "A PATH IS FORGED", W / 2, y2, cap2,
        cell=(2.1, 4.3), tracking=2.0, seed=3, phases=phases, gaps=.02,
        align="center", ramp=(0, 1, 2, 5, 10, 9, 6), tones=(1, 4, 6),
    )
    yr = y2 + cap2 + 30                                                 # the lozenge rule
    line1, line2 = "building things to understand them.", "human curiosity × machine intelligence"
    bin_size = 8.5
    yb1, yb2 = yr + 82, yr + 95
    h = yb2 + 26
    inscr_w = max(w1, w2)
    text_w = max(len(line2) * CH, len(BINARY_ROW2) * bin_size * 0.6)
    keep = [
        (W / 2 - inscr_w / 2 - 8, y1 - 6, inscr_w + 16, y2 + cap2 - y1 + 14),
        (W / 2 - text_w / 2 - 12, yr + 12, text_w + 24, yb2 + 8 - (yr + 12)),
    ]
    fcss, fld = ground(uid, t, h, keep, gain=1.05)
    css = fcss + f"""
#{uid} .nm {{ animation: {uid}-crest {cycle}s linear infinite; }}
@keyframes {uid}-crest {{ 0%, 6%, 100% {{ stroke: {t['ink']}; }} 3% {{ stroke: {t['hot']}; }} }}"""
    bin_op = 0.58 if theme == "dark" else 0.62
    body = [
        fld,
        name.paths(WIDTHS, t["ink"], phases, "nm", lambda ph: ph / phases * 3.2 - cycle + 2.5),
        rule(W / 2 - 150, W / 2 + 150, yr, t, lozenge=True),
        text(W / 2, yr + 30, line1, 16, t["text"], anchor="middle"),
        text(W / 2, yr + 56, line2, 16, t["muted"], anchor="middle"),
        text(W / 2, yb1, BINARY_ROW1, bin_size, t["muted"], anchor="middle", opacity=bin_op),
        text(W / 2, yb2, BINARY_ROW2, bin_size, t["muted"], anchor="middle", opacity=bin_op),
    ]
    return svg(
        uid, round(h), t, css, "\n".join(body),
        "beyond a veil a path is forged. building things to understand them. human curiosity × machine intelligence",
    )


def preview(out):
    """Write the pages the checks run on: check.html (every SVG inline, for check_svg_diagrams.py)
    and readme-<theme>.html (the SVGs as images in a GitHub-width column, for screenshots)."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    names = ("header",)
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


if __name__ == "__main__":
    for theme, t in THEMES.items():
        s = header(theme, t)
        ElementTree.fromstring(s)   # GitHub shows the SVG as an image, which must be well-formed XML or it is a broken icon
        (ROOT / "assets" / f"header-{theme}.svg").write_text(s)
    print("built", len(THEMES), "svgs")
    if "--preview" in sys.argv:
        preview(sys.argv[sys.argv.index("--preview") + 1])
