"""Make every drawing in this folder and docs/how-it-works.svg. Sizes come from case.py, so the drawings follow the case.

    python drawings/draw.py
"""
from pathlib import Path
import math, os, sys
here = Path(__file__).resolve().parent
sys.path[:0] = [str(here), str(here.parent)]
os.environ.pop('ASKFLASH_LID', None)
import numpy as np
from case import *
from plate import DUMMY
from sheet import Sheet, PAPER, INK, YELLOW, GRAY, SOFT, LINE

# From Waveshare's own drawing of the board, not measured by us.
GLASS_D, PICTURE_D, BOARD_D = 46.0, 36.75, 43.5
# The deep back is 1.35 mm taller and nothing else moves.
DEEP = 1.35
FRONT, LID, TOTAL = housing(), back(), RING_Z + RING_T
WHITE = '#ffffff'
mm = lambda v: f'{v:.2f}'
polar = lambda r, a: (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))


def cut(solid, at=0):
    """The outline of a solid sawn through at x=at, as (y, z) in mm."""
    return solid.transform(np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, -at]], float)).slice(0).to_polygons()


def star(s, x, y, k, squeeze=1, flip=1):
    """The Askflash star, k px per mm."""
    pts = [(x + (a - 49.5) * .215 * k * flip, y + (b - 48.5) * .215 * k * squeeze) for a, b in MARK]
    s.path('M' + 'L'.join(f'{a:.2f} {b:.2f}' for a, b in pts) + 'Z', fill=YELLOW, stroke=YELLOW, width=1.29 * k * (1 + squeeze) / 2)


def front_view():
    s = Sheet(1200, 880, f'Front view. The case is 55 mm across, its front face {FACE_OD:g} mm, the opening {2 * GLASS_R:g} mm, the glass {GLASS_D:g} mm and the picture {PICTURE_D:g} mm')
    k, cx, cy = 9.6, 600, 580
    s.circle(cx, cy, OD / 2 * k, WHITE); s.circle(cx, cy, FACE_OD / 2 * k, SOFT)
    s.circle(cx, cy, GLASS_R * k, PAPER); s.circle(cx, cy, GLASS_D / 2 * k, INK, 'none', 0)
    for i, (d, name) in enumerate([(OD, 'case'), (FACE_OD, 'front face'), (2 * GLASS_R, 'opening'), (PICTURE_D, 'picture')]):
        y = 62 + i * 56
        for side in (-1, 1): s.line(cx + side * d / 2 * k, y - 14, cx + side * d / 2 * k, cy, LINE, 1.6)
        s.dim(cx - d / 2 * k, y, cx + d / 2 * k, y, f'{d:g} mm {name}')
    s.circle(cx, cy, PICTURE_D / 2 * k, '#0b0b0b', GRAY, 2, '7 7'); star(s, cx, cy, k)
    x, y = polar(GLASS_D / 2, 38)
    s.label(cx + x * k, cy + y * k, 940, 760, [f'Glass {GLASS_D:g} mm', 'size from Waveshare'], dot=None)
    s.label(cx, cy + 26 * k, 300, 830, ['USB-C on this side'], 'end')
    s.save(here / 'front.svg')


def back_view():
    s = Sheet(1200, 900, f'Back view with the ring on. The ring is {RING_OD:g} mm outside and {RING_ID:g} mm inside. Two screws {2 * MOUNTS[1][0]:g} mm apart go into the board, three more sit under the ring')
    k, cx, cy = 10, 455, 500
    at = lambda x, y: (cx + x * k, cy - y * k)
    s.circle(cx, cy, RING_OD / 2 * k, INK); s.circle(cx, cy, RING_ID / 2 * k, SOFT)
    s.circle(cx, cy, (RING_ID / 2 - RADIAL_GAP) * k, WHITE); star(s, cx, cy, k)
    for i, (d, name) in enumerate([(RING_OD, '55 ring outside'), (RING_ID, f'{RING_ID:g} ring inside')]):
        y = 62 + i * 56
        for side in (-1, 1): s.line(cx + side * d / 2 * k, y - 14, cx + side * d / 2 * k, cy, LINE, 1.6)
        s.dim(cx - d / 2 * k, y, cx + d / 2 * k, y, name)
    for a in ANGLES:
        x, y = at(*polar(SCREW_R, a)); s.circle(x, y, HEAD_D / 2 * k, INK, YELLOW, 4, '8 7'); s.circle(x, y, k, 'none', YELLOW, 3)
    for x, y in MOUNTS:
        x, y = at(x, y); s.circle(x, y, CAP_R * k, SOFT); s.circle(x, y, 1.9 * k, WHITE, INK, 2.5); s.circle(x, y, .9 * k, INK, 'none', 0)
    (x1, y1), (x2, _) = at(*MOUNTS[0]), at(*MOUNTS[1])
    s.dim(x1 + CAP_R * k, y1, x2 - CAP_R * k, y1, f'{2 * MOUNTS[1][0]:g} apart', spot=.28)
    s.line(x1 - 14, cy, cx - 11 * k, cy, GRAY, 2, '8 7'); s.dim(x1, y1 + CAP_R * k, x1, cy, f'{MOUNTS[0][1]:g}')
    s.text(1140, 850, 'mm', 24, 'end', GRAY)
    s.path(f'M{cx - USB_W / 2 * k:.1f} {cy + 28.4 * k:.1f}h{USB_W * k:.1f}', stroke=INK, width=8, stroke_linecap='round'); s.text(cx, cy + 28.4 * k + 34, 'USB-C', 24)
    x, y = polar(OD / 2, 48); s.label(cx + x * k, cy - y * k, 830, 180, ['Magnetic ring', f'about {RING_T:g} thick', 'covers the 3 case screws'], dot=None)
    x, y = at(*MOUNTS[1]); s.label(x + CAP_R * k, y, 830, 384, ['2 screws into the board', 'M2 x 4 with the standard back', 'M2 x 6 with the deep back'], dot=None)
    x, y = at(*polar(SCREW_R, 320)); s.label(x + CAP_R * k + 2, y, 830, 660, ['3 screws hold it together', 'M2 x 6, under the ring', f'on a circle {2 * SCREW_R:g} across'], dot=None)
    s.save(here / 'back.svg')


def side_view():
    s = Sheet(1200, 760, f'Side view, sawn through the middle. {mm(TOTAL)} mm thick with the ring, {mm(HEIGHT)} mm without it. With the deep back {mm(TOTAL + DEEP)} mm and {mm(HEIGHT + DEEP)} mm')
    k, cx, top = 14.6, 520, 235
    place = lambda y, z: (cx + y * k, top + z * k)
    # A plain stand-in for the board: glass, screen, circuit board.
    for half, a, b, fill in ((GLASS_D / 2, .05, 1.15, INK), (19.6, 1.15, 5.05, '#4a4b4f'), (BOARD_D / 2, 5.05, 6.25, GRAY)):
        s.rect(*place(-half, a), 2 * half * k, (b - a) * k, 3, fill, 'none', 0)
    s.text(cx, top + 3.1 * k, 'Screen and board', 24, color=WHITE)
    s.rect(*place(OFFSET_Y - DUMMY[1] / 2, BAY_ROOF - .3 - DUMMY[2]), DUMMY[1] * k, DUMMY[2] * k, 10, YELLOW, INK, 2.5)
    s.text(cx + OFFSET_Y * k, top + (BAY_ROOF - .3 - DUMMY[2] / 2) * k, 'Battery', 26)
    for part in (FRONT, LID): s.loops(cut(part), place, fill=WHITE, width=2.5)
    for a in (-RING_OD / 2, RING_ID / 2): s.rect(*place(a, RING_Z), (RING_OD - RING_ID) / 2 * k, RING_T * k, 2, INK, 'none', 0)
    right, left = cx + OD / 2 * k, cx - OD / 2 * k
    for z in (0, SEAT, HEIGHT): s.line(right + (8 if z else -40), top + z * k, right + 60, top + z * k, LINE, 1.6)
    for a, b, name in ((0, SEAT, 'front'), (SEAT, HEIGHT, 'back')):
        s.dim(right + 45, top + a * k, right + 45, top + b * k, ''); s.text(right + 64, top + (a + b) / 2 * k, f'{mm(b - a)} {name}', 26, 'start')
    for z in (0, TOTAL): s.line(left + (44 if not z else -6), top + z * k, left - 60, top + z * k, LINE, 1.6)
    s.dim(left - 45, top, left - 45, top + TOTAL * k, mm(TOTAL))
    for d, y, end in ((OD, 62, top + 4.2 * k), (FACE_OD, 120, top - 8)):
        for side in (-1, 1): s.line(cx + side * d / 2 * k, y - 14, cx + side * d / 2 * k, end, LINE, 1.6)
        s.dim(cx - d / 2 * k, y, cx + d / 2 * k, y, '55 case and ring' if d == OD else f'{mm(FACE_OD)} front face')
    s.text(cx, top - 34, 'Screen side', 24, color=GRAY)
    y = top + TOTAL * k
    s.text(cx + OFFSET_Y * k, y + 34, 'Phone side', 24, color=GRAY)
    s.label(cx - 25.5 * k, top + USB_Z * k, 90, y + 120, ['USB-C opening', f'{USB_W:g} wide, {USB_H:g} high'], 'start', down=True)
    s.label(cx + 25.5 * k, y - RING_T / 2 * k, 700, y + 120, ['Magnetic ring', f'{mm(TOTAL - HEIGHT)} sticks out of the back'], 'start', dot=YELLOW, down=True)
    s.lines(90, y + 226, [f'Standard back: {mm(TOTAL)} with the ring, {mm(HEIGHT)} without'], 26); s.lines(90, y + 262, [f'Deep back: {mm(TOTAL + DEEP)} with the ring, {mm(HEIGHT + DEEP)} without'], 26)
    s.text(1140, y + 262, 'mm', 24, 'end', GRAY)
    s.save(here / 'side.svg')


def ring_view():
    s = Sheet(1200, 560, f'The ring seat, enlarged. The step in the back is {mm(RECESS)} mm deep and the ring about {RING_T:g} mm thick, so {mm(TOTAL - HEIGHT)} mm sticks out toward the phone')
    k, x0, y0 = 84, 430, 260   # x0 is the edge of the raised middle, y0 the floor of the step
    edge, inner, outer = RING_ID / 2 - RADIAL_GAP, RING_ID / 2, OD / 2
    px, py = lambda r: x0 + (r - edge) * k, lambda z: y0 - (z - RING_Z) * k
    low, first = RING_Z - 1.6, edge - 1.9
    s.loops([[(first, low), (outer, low), (outer, RING_Z), (edge, RING_Z), (edge, HEIGHT), (first, HEIGHT)]], lambda r, z: (px(r), py(z)), fill=WHITE)
    s.rect(px(inner), py(TOTAL), (outer - inner) * k, RING_T * k, 4, INK, 'none', 0)
    s.text(px((inner + outer) / 2), py(RING_Z + RING_T / 2), f'Ring, {(RING_OD - RING_ID) / 2:g} wide', 30, color=WHITE)
    s.text(px((inner + outer) / 2), py(RING_Z - .8), 'Printed back', 30)
    s.line(px(first) + 7, py(TOTAL) - 9, px(outer) + 50, py(TOTAL) - 9, LINE, 14); s.text(px((inner + outer) / 2), py(TOTAL) - 46, 'Phone', 28, color=GRAY)
    x = px(outer) + 40
    for z in (RING_Z, TOTAL): s.line(px(outer) + 8, py(z), x + 14, py(z), LINE, 1.6)
    s.dim(x, py(TOTAL), x, py(RING_Z), ''); s.lines(x + 24, py(RING_Z + RING_T / 2) - 14, [f'{mm(RING_T)} thick', 'measured'], 26)
    x = px(first) - 40
    s.line(px(first) - 8, py(HEIGHT), x - 14, py(HEIGHT), LINE, 1.6); s.line(px(edge), py(RING_Z), x - 14, py(RING_Z), LINE, 1.6, '8 6'); s.line(px(first) - 8, py(TOTAL), x - 14, py(TOTAL), LINE, 1.6)
    s.dim(x, py(HEIGHT), x, py(RING_Z), ''); s.line(x, py(TOTAL) - 26, x, py(TOTAL)); s.tip(x, py(TOTAL), math.pi / 2)
    s.text(x - 22, py(RING_Z + RECESS / 2) + 6, f'{mm(RECESS)} deep step', 26, 'end'); s.text(x - 22, py(TOTAL) - 8, f'{mm(TOTAL - HEIGHT)} sticks out', 26, 'end')
    y = py(low) + 44
    for r in (edge, inner): s.line(px(r), py(RING_Z), px(r), y + 12, LINE, 1.6)
    s.line(px(edge) - 30, y, px(edge), y); s.line(px(inner), y, px(inner) + 30, y); s.tip(px(edge), y, 0); s.tip(px(inner), y, math.pi)
    s.text(px(inner) + 44, y, f'{mm(RADIAL_GAP)} gap all around', 26, 'start'); s.text(1140, 510, 'mm', 24, 'end', GRAY)
    s.save(here / 'ring.svg')


def pocket_view():
    s = Sheet(1200, 860, f'Inside the back with USB-C at the bottom. The battery pocket is {BAY_X:g} x {BAY_Y:g} x {BAY_ROOF - BAY_Z:g} mm. Our battery is {DUMMY[0]:g} x {DUMMY[1]:g} x {DUMMY[2]:g} mm')
    k, cx, cy = 11, 420, 430
    place = lambda x, y: (cx - x * k, cy - y * k)   # looking in from the screen side turns left and right around
    s.circle(cx, cy, OD / 2 * k, WHITE)
    s.loops(LID.slice(BAY_Z + 1).to_polygons(), place, fill=SOFT, width=2.5)
    x0, x1, y0, y1 = -BAY_X / 2, BAY_X / 2, OFFSET_Y - BAY_Y / 2, OFFSET_Y + BAY_Y / 2
    s.rect(cx - DUMMY[0] / 2 * k, cy - (OFFSET_Y + DUMMY[1] / 2) * k, DUMMY[0] * k, DUMMY[1] * k, 12, YELLOW, INK, 2.5)
    s.lines(cx, cy - OFFSET_Y * k - 40, ['Battery', f'{DUMMY[0]:g} x {DUMMY[1]:g} x {DUMMY[2]:g}', 'without wires'], 28, 'middle', second=INK)
    for x, yy in MOUNTS: s.circle(*place(x, yy), PASS_R * k, PAPER, INK, 2.5)
    s.text(cx, cy + 24.2 * k, 'USB-C', 24)
    # Sizes of the pocket, out to the right and below the labels.
    gx = cx + 31.5 * k
    for v in (y0, y1): s.line(cx + BAY_X / 2 * k, cy - v * k, gx + 14, cy - v * k, LINE, 1.6)
    s.dim(gx, cy - y1 * k, gx, cy - y0 * k, ''); s.lines(gx + 24, cy - OFFSET_Y * k - 16, [f'{BAY_Y:g} pocket', f'{BAY_ROOF - BAY_Z:g} deep'], 28)
    gy = cy + 32.5 * k
    for v in (x0, x1): s.line(cx + v * k, cy - y0 * k, cx + v * k, gy + 14, LINE, 1.6)
    s.dim(cx + x0 * k, gy, cx + x1 * k, gy, f'{BAY_X:g} pocket', 28)
    x, y = place(-9.5, 10.6); s.label(x, y, 860, 110, ['Open corner', 'the battery wires', 'come out here'], 'start')
    x, y = place(*polar(SCREW_R, 220)); s.label(x, y, 860, 690, ['Case screw, 3 of these', f'hole {2.4:g}, head {HEAD_D:g}'], 'start')
    s.text(1140, 810, 'mm', 24, 'end', GRAY)
    s.save(here / 'pocket.svg')


def exploded_view():
    s = Sheet(1200, 1580, 'All the parts pulled apart, from the screen down to the ring: printed front, board with screen, insulating sheet, battery, printed back with star, 2 board screws, 3 case screws, magnetic ring')
    k, q, cx, tx = 9, .34, 400, 744
    e = lambda y, r, **o: s.ellipse(cx, y, r * k, r * k * q, **o)

    def barrel(y, r0, r1, h, fill=WHITE):
        """The outside wall of a round part, from r0 at the top to r1 below."""
        s.path(f'M{cx - r0 * k:.1f} {y:.1f}L{cx - r1 * k:.1f} {y + h * k:.1f}A{r1 * k:.1f} {r1 * k * q:.1f} 0 0 0 {cx + r1 * k:.1f} {y + h * k:.1f}L{cx + r0 * k:.1f} {y:.1f}', fill=fill)

    def flat(section, y, **o): s.loops(section, lambda a, b: (cx - a * k, y - b * k * q), **o)

    def screw(x, y, long):
        s.rect(x - 9, y - long * k, 18, long * k + 6, 3, SOFT, INK, 2.5)   # goes in from the phone side
        for i in range(1, int(long * k / 9) + 1): s.line(x - 8, y - i * 9 + 3, x + 8, y - i * 9, INK, 2)
        s.rect(x - 18, y, 36, 18, 5, INK, INK, 2)

    def name(y, rows, r=24.0): s.line(cx + r * k + 14, y, tx - 16, y, LINE, 2.5); s.lines(tx, y - (14 if len(rows) > 1 else 0), rows, 28)
    s.line(cx, 60, cx, 1500, LINE, 2, '4 10')
    # Front
    y = 130; barrel(y, FACE_OD / 2, OD / 2, SEAT * .8); e(y, FACE_OD / 2, fill=WHITE); e(y, GLASS_R, fill=SOFT)
    name(y + 26, ['Front', '1, printed in white'], 27)
    # Board
    y = 372; barrel(y + 14, BOARD_D / 2, BOARD_D / 2, 4.5, GRAY); barrel(y, GLASS_D / 2, GLASS_D / 2, 1.2, INK); e(y, GLASS_D / 2, fill=INK); s.ellipse(cx, y, PICTURE_D / 2 * k, PICTURE_D / 2 * k * q, '#0b0b0b', GRAY, 2); star(s, cx, y, k, q)
    s.rect(cx - 4.5 * k, y + 111, 9 * k, 3.2 * k, 12, SOFT, INK, 2.5)
    name(y + 26, ['Board with screen', '1, ESP32-S3-Touch-AMOLED-1.43'])
    # Sheet and battery
    y = 566; flat(guard().slice(BAY_Z - .1).to_polygons(), y, fill=WHITE); name(y, ['Insulating sheet', '1, cut from the template'], 14)
    y = 690; w, d, h = DUMMY[0] * k, DUMMY[1] * k * q, DUMMY[2] * k
    s.rect(cx - w / 2, y - d / 2 + h, w, d, 12, YELLOW); s.rect(cx - w / 2, y - d / 2, w, d + h, 12, YELLOW); s.rect(cx - w / 2, y - d / 2, w, d, 12, YELLOW)
    for i, c in ((0, INK), (1, '#c8372d')): s.path(f'M{cx + w / 2 - 34 + 14 * i:.1f} {y - d / 2:.1f}c0 -30 30 -10 40 -34', stroke=c, width=5, stroke_linecap='round')
    name(y + 14, ['Battery', f'1, {DUMMY[0]:g} x {DUMMY[1]:g} x {DUMMY[2]:g} mm'], 14)
    # Back
    y = 890; barrel(y, OD / 2, OD / 2, 6.65); e(y, OD / 2, fill=WHITE); flat(LID.slice(CEILING - .3).to_polygons(), y, fill=SOFT, width=2)
    name(y + 26, ['Back with the star', '1, printed in white and yellow'], 27.5)
    # Screws
    y = 1122
    for x, _ in MOUNTS: screw(cx - x * k, y, 4)
    name(y - 4, ['2 screws into the board', 'M2 x 4, or M2 x 6 with the deep back'], 18)
    y = 1260
    for a in ANGLES:
        x, b = polar(SCREW_R, a); screw(cx - x * k, y - b * k * q * .4, 6)
    name(y - 4, ['3 case screws', 'M2 x 6'], 21.5)
    # Ring
    y = 1424; barrel(y, RING_OD / 2, RING_OD / 2, RING_T, INK); e(y, RING_OD / 2, fill=INK); e(y, RING_ID / 2, fill=PAPER, stroke=PAPER)
    s.line(cx, y - RING_ID / 2 * k * q + 6, cx, y + RING_ID / 2 * k * q - 6, LINE, 2, '4 10')
    name(y + 6, ['Magnetic ring', f'1, {RING_OD:g} outside, {RING_ID:g} inside'], 27.5)
    s.text(cx, 34, 'Screen side', 24, color=GRAY); s.text(cx, 1546, 'Phone side', 24, color=GRAY)
    s.save(here / 'exploded.svg')


def sockets_view():
    s = Sheet(1200, 760, 'The back of the board with USB-C at the bottom. The I2C and UART sockets on both sides of USB-C come off for the standard back. The battery plugs into the BAT socket at the top left')
    k, cx, cy = 13, 600, 380
    at = lambda x, y: (cx + x * k, cy - y * k)

    def block(x, y, w, h, turn=0, fill=WHITE, stroke=INK, width=3, r=5):
        a, b = at(x, y); s.rect(a - w * k / 2, b - h * k / 2, w * k, h * k, r, fill, stroke, width, turn=(turn, a, b) if turn else None)
    s.circle(cx, cy, BOARD_D / 2 * k, SOFT)
    for x, y in BRASS: s.circle(*at(x, y), 1.75 * k, YELLOW); s.circle(*at(x, y), .95 * k, PAPER)
    for x in (-16.2, 16.2): block(x, 0, 2.6, 9, fill=INK, r=3)
    block(0, -18.6, 9, 7.4, fill=WHITE); s.text(*at(0, -18.2), 'USB-C', 24)
    block(-9.6, 11.8, 7.2, 4.6); s.text(*at(-9.6, 11.6), 'BAT', 24)
    a, b = at(-9.6, 11.8); s.text(a - 18, b - 2.3 * k - 20, '+', 30); s.text(a + 24, b - 2.3 * k - 20, '\u2212', 30)
    for x, turn in ((-11.7, 35), (11.7, -35)):
        block(x, -15.5, 6.6, 4.4, turn, YELLOW, INK, 4)
        a, b = at(x, -15.5)
        for d in (-1, 1): s.line(a - 17, b - 17 * d, a + 17, b + 17 * d, INK, 6)
    x, y = at(-11.7, -15.5); s.label(x - 46, y - 4, 60, 560, ['I2C socket', 'comes off'], 'start', dot=None, back=True)
    x, y = at(11.7, -15.5); s.label(x + 46, y - 4, 1000, 560, ['UART socket', 'comes off'], 'start', dot=None)
    x, y = at(-13.1, 13.9); s.label(x, y, 60, 110, ['Battery socket', 'stays on'], 'start', dot=None, back=True)
    x, y = at(15.75, 11.6); s.label(x + 1.75 * k, y, 930, 180, ['Threaded posts', '2 of the 4 get a screw'], 'start', dot=None)
    s.text(cx, 712, 'Standard back only. The deep back has room for both sockets in the 3D model.', 24, color=GRAY)
    s.save(here / 'sockets.svg')


def how_view(path):
    s = Sheet(1200, 580, 'How it works. You talk to the iPhone app. It sends the recording to the helper on your Mac. The helper asks your own Claude or Codex to write a small program. The app shows it first and then sends it to the Askflash over Wi-Fi')
    y = 220

    def arrow(x0, x1, yy, text, below=False, dash=None):
        s.line(x0, yy, x1 + (-12 if x1 > x0 else 12), yy, INK, 5, dash); s.tip(x1, yy, 0 if x1 > x0 else math.pi, 22)
        for i, row in enumerate(text): s.text((x0 + x1) / 2, yy + (34 + i * 28 if below else -34 - (len(text) - 1 - i) * 28), row, 22)
    # Askflash
    s.circle(160, y, 98, WHITE, width=5); s.circle(160, y, 78, INK, 'none', 0); star(s, 160, y, 3.7)
    # iPhone
    s.rect(405, y - 125, 130, 250, 26, INK, INK, 5); s.rect(415, y - 115, 110, 230, 18, WHITE, 'none', 0); s.circle(470, y - 20, 34, INK, 'none', 0); star(s, 470, y - 20, 1.7); s.rect(432, y + 56, 76, 28, 14, YELLOW, 'none', 0)
    # Mac
    s.rect(745, y - 90, 230, 150, 14, INK, INK, 5); s.rect(757, y - 78, 206, 126, 6, WHITE, 'none', 0); s.path(f'M728 {y + 66}H992L978 {y + 88}H742Z', fill=INK)
    for i, w in enumerate((120, 84, 148, 60)): s.rect(777, y - 58 + i * 25, w, 11, 5, YELLOW if i == 2 else LINE, 'none', 0)
    arrow(541, 738, y - 34, ['your voice']); arrow(738, 541, y + 22, ['small program'], True)
    arrow(399, 266, y, ['over your', 'Wi-Fi'])
    # Claude or Codex
    s.line(860, y + 96, 860, y + 172, INK, 5, '2 12'); s.rect(690, y + 180, 340, 66, 33, YELLOW, INK, 4); s.text(860, y + 213, 'Your Claude or Codex', 26)
    for x, rows in ((160, ['Askflash', 'runs the program']), (470, ['iPhone app', 'shows it to you first'])): s.lines(x, y + 172, rows, 28, 'middle')
    s.lines(1010, y - 40, ['Your Mac', 'the helper', 'runs here'], 28)
    s.text(600, 540, 'No Askflash server and no Askflash account. You use your own.', 24, color=GRAY)
    s.save(path)


if __name__ == '__main__':
    front_view(); back_view(); side_view(); ring_view(); pocket_view(); exploded_view(); sockets_view()
    how_view(here.parents[1] / 'docs/how-it-works.svg')
    print('Drawings written')
