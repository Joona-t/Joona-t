"""Charcoal glyph ink for the profile SVGs: the lovespark.love basalt / cream look, as vectors.

The site draws its wordmark and section titles as letterforms filled with dense hatching glyphs
(╷ ┆ ╎ ¦ │ ┃ ║: strokes only, never dots) and lays a faint field of the same glyphs behind the page
(assets/glyph-field.js: value noise -> 4x4 Bayer threshold -> density ramp). This module does the same
for an SVG that GitHub shows as an image, where no web font, script or canvas is available:

  - a glyph is not a character but its strokes: short vertical line segments in a cell. Nothing depends
    on the reader's fonts, and it is sharp at any zoom;
  - lettering() sets a line of Cinzel (scripts/fonts/Cinzel.woff2, OFL) into a mask with Pillow, walks a
    cell grid over it and clips every glyph's strokes to the letter, so the edges of the letters are the
    real outlines while the fill is hatching, with a few dry gaps like charcoal;
  - field() is the page field: the site's noise, dither and ramp, thinned to nothing inside the rectangles
    that hold text.

Strokes that share a weight, a strength and an animation phase are one <path>, so a whole card is a few
dozen elements.
"""
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT_FILE = Path(__file__).resolve().parent / "fonts" / "Cinzel.woff2"
SS = 8                      # mask pixels per SVG unit
THIN, HEAVY = "t", "h"

# Each ramp glyph as (stroke weight, x offsets in cell widths, y intervals in cell heights), faintest first.
RAMP = [
    ("╷", THIN, (0,), ((.52, .97),)),
    ("┆", THIN, (0,), ((.05, .27), (.39, .61), (.73, .95))),
    ("╎", THIN, (0,), ((.05, .43), (.57, .95))),
    ("¦", THIN, (0,), ((.03, .45), (.55, .97))),
    ("│", THIN, (0,), ((.03, .97),)),
    ("┃", HEAVY, (0,), ((.03, .97),)),
    ("║", THIN, (-.24, .24), ((.03, .97),)),
]
BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5]
ALPHAS = (.62, .8, 1)       # three strengths of ink: charcoal is never one flat tone


def _font(size, weight):
    f = ImageFont.truetype(str(FONT_FILE), size)
    f.set_variation_by_axes([weight])
    return f


def _cap_ratio(weight):
    """Cap height of the font as a fraction of its size."""
    f = _font(1000, weight)
    l, t, r, b = f.getbbox("H")
    return (b - t) / 1000


def set_line(s, cap_h, weight=900, width=None, tracking=0.0):
    """Set one line of capitals. Returns (mask, w, h): an "L" image at SS px per unit and its size in units.
    cap_h is the height of the capitals in units. width, if given, spreads the letters to exactly that width."""
    size = cap_h / _cap_ratio(weight)
    f = _font(size * SS, weight)
    adv = [f.getlength(s[:i]) / SS for i in range(len(s) + 1)]          # pen positions, kerning included
    ink_l, top, ink_r, bottom = f.getbbox(s)
    natural = (ink_r - ink_l) / SS
    if width is not None and len(s) > 1:
        tracking = (width - natural) / (len(s) - 1)
    w = natural + tracking * (len(s) - 1)
    pad = 2                                                             # units of air round the ink
    cap_top = f.getbbox("H")[1]
    desc = max(bottom - (cap_top + cap_h * SS), 0) / SS                 # J and Q hang below the line
    h = cap_h + desc
    m = Image.new("L", (math.ceil((w + 2 * pad) * SS), math.ceil((h + 2 * pad) * SS)), 0)
    d = ImageDraw.Draw(m)
    for i, ch in enumerate(s):
        d.text(((adv[i] + tracking * i + pad) * SS - ink_l, pad * SS - cap_top), ch, font=f, fill=255)
    return m, w, h, pad


def _runs(col, y0, y1):
    """Inside runs of a mask column (bytes) between pixel rows y0 and y1, as (start, end) pixel rows."""
    out, start = [], None
    for y in range(max(y0, 0), min(y1, len(col))):
        if col[y] >= 128:
            if start is None:
                start = y
        elif start is not None:
            out.append((start, y)); start = None
    if start is not None:
        out.append((start, min(y1, len(col))))
    return out


class Ink:
    """Collects strokes and writes them as a few <path> elements."""

    def __init__(self):
        self.d = {}

    def stroke(self, x, y1, y2, weight, alpha, phase=0):
        if y2 - y1 < .45:
            return
        self.d.setdefault((phase, weight, alpha), []).append(f"M{x:.1f} {y1:.1f}V{y2:.1f}")

    def paths(self, widths, colour, phases=1, cls="", delay=None, opacity=1.0):
        """SVG for the collected strokes. delay(phase) gives each phase group's animation-delay in seconds."""
        out = []
        for ph in range(phases):
            inner = "".join(
                f'<path d="{"".join(segs)}" stroke-width="{widths[w]}" stroke-opacity="{a * opacity:.2f}"/>'
                for (p, w, a), segs in sorted(self.d.items()) if p == ph)
            if not inner:
                continue
            style = f' style="animation-delay:{delay(ph):.2f}s"' if delay else ""
            out.append(f'<g{f" class={chr(34)}{cls}{chr(34)}" if cls else ""}{style}>{inner}</g>')
        return f'<g data-art="1" aria-hidden="true" fill="none" stroke="{colour}">{"".join(out)}</g>'


def lettering(ink, s, x, y, cap_h, cell=(3.0, 6.0), weight=900, width=None, tracking=0.0, seed=7, phases=1,
              gaps=.05, align="left", ramp=(1, 2, 3, 4, 9, 7, 5), tones=(2, 4, 5)):
    """Draw the line s in charcoal hatching with its cap top at y. x is the left edge, or the centre when
    align="center". ramp weighs the seven glyphs (faintest first) and tones the three ink strengths: small
    lettering wants both heavier, or it reads as dust. Returns (left, top, width, height) of the ink."""
    mask, w, h, pad = set_line(s, cap_h, weight, width, tracking)
    left = x - w / 2 if align == "center" else x
    cw, ch = cell
    rng = random.Random(seed)
    px = mask.load()
    mw, mh = mask.size
    cols, rows = math.ceil(w / cw), math.ceil(h / ch)
    span = w + h * .7
    column = {}                                                         # mask columns, read once each
    for c in range(cols):
        for r in range(rows):
            if rng.random() < gaps:                                     # a dry gap
                continue
            # dense glyphs carry the letter; a lighter one now and then keeps it from reading as a flat fill
            g = RAMP[rng.choices(range(len(RAMP)), weights=ramp)[0]]
            alpha = ALPHAS[rng.choices((0, 1, 2), weights=tones)[0]]
            jx = (rng.random() - .5) * cw * .22
            phase = int(((c * cw + r * ch * .7) / span) * phases) % phases
            for off in g[2]:
                ux = c * cw + cw / 2 + off * cw + jx                    # units from the line's left ink edge
                mx = int((ux + pad) * SS)
                if not 0 <= mx < mw:
                    continue
                col = column.get(mx)
                if col is None:
                    col = column[mx] = bytes(px[mx, yy] for yy in range(mh))
                for a, b in g[3]:
                    y0, y1 = int((r * ch + a * ch + pad) * SS), int((r * ch + b * ch + pad) * SS)
                    for s0, s1 in _runs(col, y0, y1):
                        ink.stroke(left + ux, y + s0 / SS - pad, y + s1 / SS - pad, g[1], alpha, phase)
    return left, y, w, h


def _hash(x, y):
    h = (x * 374761393 + y * 668265263) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return (h ^ (h >> 16)) / 4294967295


def _vnoise(x, y):
    xi, yi = math.floor(x), math.floor(y)
    xf, yf = x - xi, y - yi
    u, v = xf * xf * (3 - 2 * xf), yf * yf * (3 - 2 * yf)
    a, b, c, d = _hash(xi, yi), _hash(xi + 1, yi), _hash(xi, yi + 1), _hash(xi + 1, yi + 1)
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v


def _smooth(e0, e1, x):
    k = min(1, max(0, (x - e0) / (e1 - e0)))
    return k * k * (3 - 2 * k)


def field(ink, w, h, keep_out=(), t=0.0, cell=(9, 15), inset=6, gain=1.0, phase=0):
    """The site's glyph field over a w x h panel: strands of hatching, stretched vertically. keep_out is a list of
    (x, y, w, h) rectangles the field fades to nothing inside (and thins near), so text stays on clean ground.
    t moves the noise: fields built at different t cross-fade into a slow drift."""
    cw, ch = cell
    for r in range(int((h - 2 * inset) // ch)):
        for c in range(int((w - 2 * inset) // cw)):
            x, y = inset + c * cw + cw / 2, inset + r * ch
            quiet = 1.0
            for kx, ky, kw, kh in keep_out:
                dx = max(kx - x, 0, x - (kx + kw))
                dy = max(ky - (y + ch), 0, y - (ky + kh))
                quiet = min(quiet, _smooth(2, 46, math.hypot(dx, dy)))
            s = (.65 * _vnoise(c * .11 + t * .9, r * .022 * 4 - t * .7) + .35 * _vnoise(c * .31 - t * .5, r * .07 * 4 + t * .6))
            s = s * 1.45 * gain * quiet - .02 + (BAYER[(r & 3) * 4 + (c & 3)] / 16 - .5) * .22
            g = max(0, min(len(RAMP), math.floor(s * (len(RAMP) + 1))))
            if not g or quiet < .05:
                continue
            _, weight, offs, ivals = RAMP[g - 1]
            alpha = round(.55 + .45 * g / len(RAMP), 2)                 # denser glyphs carry a touch more ink
            for off in offs:
                for a, b in ivals:
                    ink.stroke(x + off * cw, y + a * ch, y + b * ch, weight, alpha, phase)
