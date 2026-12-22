"""A small SVG drawing board: shapes in mm, dimension lines, and text as outlines so it looks the same everywhere."""
from html import escape
from pathlib import Path
import math
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

PAPER, INK, YELLOW, GRAY, SOFT, LINE = '#faf9f5', '#202124', '#ffd039', '#6b6862', '#e7e3d8', '#b4afa3'
FONT = TTFont(Path(__file__).resolve().parents[2] / 'firmware/tools/Inter_28pt-Bold.ttf')   # SIL Open Font License
CMAP, GLYPHS, EM = FONT.getBestCmap(), FONT.getGlyphSet(), FONT['head'].unitsPerEm


def width(text, size):
    return sum(GLYPHS[CMAP[ord(c)]].width for c in text) * size / EM


class Sheet:
    def __init__(self, w, h, title):
        self.w, self.h, self.title, self.used, self.out = w, h, title, {}, []
        self.boxes = []   # where text went, to catch overlaps

    # Pixels
    def add(self, tag, **k):
        self.out.append(f'<{tag} ' + ' '.join(f'{a.replace("_", "-")}="{v if isinstance(v, str) else format(v, ".2f").rstrip("0").rstrip(".")}"' for a, v in k.items()) + '/>')

    def line(self, x1, y1, x2, y2, color=INK, width=2.5, dash=None):
        self.add('path', d=f'M{x1:.2f} {y1:.2f}L{x2:.2f} {y2:.2f}', stroke=color, stroke_width=width, fill='none', stroke_linecap='round', **({'stroke_dasharray': dash} if dash else {}))

    def circle(self, x, y, r, fill='none', stroke=INK, width=3, dash=None):
        self.add('circle', cx=x, cy=y, r=r, fill=fill, stroke=stroke, stroke_width=width, **({'stroke_dasharray': dash} if dash else {}))

    def ellipse(self, x, y, rx, ry, fill='none', stroke=INK, width=3):
        self.add('ellipse', cx=x, cy=y, rx=rx, ry=ry, fill=fill, stroke=stroke, stroke_width=width)

    def rect(self, x, y, w, h, r=0, fill='none', stroke=INK, width=3, dash=None, turn=None):
        extra = ({'stroke_dasharray': dash} if dash else {}) | ({'transform': 'rotate(%g %.2f %.2f)' % turn} if turn else {})
        self.add('rect', x=x, y=y, width=w, height=h, rx=r, fill=fill, stroke=stroke, stroke_width=width, **extra)

    def path(self, d, fill='none', stroke=INK, width=3, **k):
        self.add('path', d=d, fill=fill, stroke=stroke, stroke_width=width, stroke_linejoin='round', fill_rule='evenodd', **k)

    def loops(self, loops, place, **k):
        """Closed outlines from the case geometry. place turns mm into pixels."""
        self.path(''.join('M' + 'L'.join('%.2f %.2f' % place(*p) for p in loop) + 'Z' for loop in loops), **k)

    def text(self, x, y, text, size=26, anchor='middle', color=INK, patch=False):
        """y is the middle of the capitals."""
        w = width(text, size)
        left = x - w * {'start': 0, 'middle': .5, 'end': 1}[anchor]
        if patch: self.add('rect', x=left - 9, y=y - size * .62, width=w + 18, height=size * 1.24, rx=6, fill=PAPER)
        self.boxes.append((left, y - size * .5, left + w, y + size * .5, text))
        k, at, uses = size / EM, 0, []
        for c in text:
            name = CMAP[ord(c)]
            if c != ' ':
                if name not in self.used:
                    pen = SVGPathPen(GLYPHS, ntos=lambda v: str(round(v))); GLYPHS[name].draw(pen); self.used[name] = pen.getCommands()
                uses.append(f'<use href="#{name}" x="{round(at)}"/>')
            at += GLYPHS[name].width
        self.out.append(f'<g fill="{color}" transform="matrix({k:.5f} 0 0 {-k:.5f} {left:.2f} {y + size * .364:.2f})">' + ''.join(uses) + '</g>')

    def lines(self, x, y, rows, size=26, anchor='start', color=INK, gap=1.35, second=GRAY):
        for i, row in enumerate(rows): self.text(x, y + i * size * gap, row, size if not i else size * .86, anchor, color if not i else second)

    def tip(self, x, y, angle, size=13, color=INK):
        a, b = angle + 2.75, angle - 2.75
        self.add('path', d=f'M{x:.2f} {y:.2f}L{x + size * math.cos(a):.2f} {y + size * math.sin(a):.2f}L{x + size * math.cos(b):.2f} {y + size * math.sin(b):.2f}Z', fill=color)

    def dim(self, x1, y1, x2, y2, text, size=26, spot=.5):
        """A dimension line with arrows at both ends. Text sits on it, in the middle or at spot."""
        a = math.atan2(y2 - y1, x2 - x1)
        self.line(x1, y1, x2, y2); self.tip(x1, y1, a + math.pi); self.tip(x2, y2, a)
        if text: self.text(x1 + (x2 - x1) * spot, y1 + (y2 - y1) * spot, text, size, patch=True)

    def label(self, x, y, tx, ty, rows, anchor='start', size=26, dot=INK, down=False, back=False):
        """A line from a part to its name. down leaves from above the name, back from its far end."""
        first = width(rows[0], size)
        if down: end, stop = tx + 24, ty - size
        elif back: end, stop = tx + first + 14, ty
        else: end, stop = (tx - 14 if anchor == 'start' else tx + 14), ty
        self.line(x, y, end, stop)
        if dot: self.add('circle', cx=x, cy=y, r=6, fill=dot)
        self.lines(tx, ty, rows, size, anchor)

    def save(self, path):
        for i, a in enumerate(self.boxes):
            assert a[0] > 14 and a[2] < self.w - 14 and a[1] > 8 and a[3] < self.h - 8, f'{path}: "{a[4]}" leaves the sheet'
            for b in self.boxes[i + 1:]:
                assert a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1], f'{path}: "{a[4]}" and "{b[4]}" overlap'
        defs = ''.join(f'<path id="{n}" d="{d}"/>' for n, d in self.used.items())
        name = escape(self.title, quote=True)
        Path(path).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" role="img" aria-label="{name}">\n<title>{name}</title>\n'
                              f'<defs>{defs}</defs>\n<rect width="{self.w}" height="{self.h}" rx="36" fill="{PAPER}"/>\n' + '\n'.join(self.out) + '\n</svg>\n')
