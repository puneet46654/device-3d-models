"""Advantech MIC-770. Datasheet envelope: 192 (W) x 230 (D) x 77 (H) mm.
Axes: X = width, Y = depth (front face at y=0, rear at y=230), Z = up.
Run: blender -b --factory-startup -P mic770.py -- <out.glb> [preview_dir]
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *  # noqa: F401,F403,E402
import kit  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
reset()
W, D, H = 192.0, 230.0, 77.0

g1 = grain_image("grain_powder", low=.03, high=.22, strength=.55, seed=3)
mat("anodised", (.066, .063, .077), metal=.5, rough=.5, grain=g1, grain_amt=.35)
mat("chassis", (.022, .022, .025), metal=.25, rough=.5, grain=g1, grain_amt=.6)
mat("plate", (.019, .019, .021), metal=.2, rough=.46, grain=g1, grain_amt=.5)
mat("plastic_black", (.012, .012, .013), rough=.42)
mat("rubber", (.012, .012, .012), rough=.85)
mat("void", (.002, .002, .002), rough=1)
mat("metal_tin", (.72, .69, .62), metal=1, rough=.3)
mat("metal_nickel", (.78, .77, .74), metal=1, rough=.22)
mat("screw_black", (.03, .03, .032), metal=.7, rough=.38)
mat("gold", (.95, .68, .28), metal=1, rough=.25)
mat("usb_blue", (.012, .05, .42), rough=.4)
mat("vga_blue", (.015, .035, .36), rough=.42)
mat("dsub_green", (.012, .05, .04), rough=.5)
mat("audio_green", (.36, .68, .36), rough=.4)
mat("audio_pink", (.62, .16, .28), rough=.4)
mat("term_green", (.03, .19, .085), rough=.45)
mat("print", (.62, .64, .67), rough=.6)
mat("print_dark", (.008, .009, .016), rough=.75)
mat("logo_plate", (.035, .042, .06), rough=.45)
mat("logo_white", (.86, .88, .9), rough=.5)
mat("label", (.56, .56, .54), rough=.45)
mat("label_ink", (.02, .02, .02), rough=.6)
mat("led_off", (.05, .05, .045), rough=.25)
mat("led_green", (.1, .9, .15), rough=.3, emit=(.12, 1, .12), emit_strength=3)
mat("led_lens_a", (.55, .33, .08), rough=.3)
mat("led_lens_g", (.12, .38, .12), rough=.3)

front = Panel(frame((0, 0, 0), (1, 0, 0), (0, -1, 0)))       # u = x, v = z
rear = Panel(frame((W, D, 0), (-1, 0, 0), (0, 1, 0)))
left = Panel(frame((0, D, 0), (0, -1, 0), (-1, 0, 0)))       # u = D - y
right = Panel(frame((W, 0, 0), (0, 1, 0), (1, 0, 0)))        # u = y
top = Panel(frame((0, 0, 0), (1, 0, 0), (0, 0, 1)))          # u = x, v = y
bottom = Panel(frame((W, 0, 0), (-1, 0, 0), (0, 0, -1)))     # v = y

# ================================================================ front panel I/O
F = "Ports_Front"
P = front
S = "Screen_Print"

# power button + status LEDs
P.hole(circle(10.5, 36.5, 5.0, 64), 4)
P.add(lathe([(5.0, -.2), (4.95, .35), (4.6, .55), (4.3, .35), (4.2, -.2), (4.2, -3), (5.0, -3)], 10.5, 36.5, "plastic_black", 80), F)
P.add(lathe([(1.35, .5), (2.6, .62), (3.8, .5), (4.1, .2), (4.1, -3), (1.35, -3)], 10.5, 36.5, "plastic_black", 80), F)
P.add(lathe([(0, .5), (1.3, .46), (1.3, -2), (0, -2)], 10.5, 36.5, "led_green", 40), F)
for v, s in ((55, "TX1"), (50.4, "RX1"), (45.8, "TX2"), (41.2, "RX2"), (36.6, None)):
    P.hole(circle(19.8, v, 1.25, 32), 4)
    P.add(lathe([(0, -.9), (.8, -1.0), (1.2, -1.4), (1.2, -3), (0, -3)], 19.8, v, "led_off", 32), F)
    if s:
        P.add(text(s, 21.8, v, 1.75, "print", align="LEFT", sx=1.12), S)

# 3.5 mm audio jacks
for v, m in ((51.2, "audio_green"), (39.2, "audio_pink")):
    P.hole(circle(31.6, v, 3.95, 64), 4)
    P.add(lathe([(1.8, -9), (1.8, .9), (2.1, 1.2), (3.35, 1.2), (3.75, .85), (3.75, -4)], 31.6, v, m, 80), F)
    P.add(lathe([(0, -9), (1.85, -9)], 31.6, v, "void", 48), F)
    P.add(lathe([(1.79, -2.6), (1.68, -2.8), (1.68, -3.4), (1.79, -3.6)], 31.6, v, "metal_tin", 48), F)

# LAN 2 / LAN 1 with dual USB below each
for u in (48.2, 68.2):
    rj45(P, F, u, 56.8, leds=("led_lens_a", "led_lens_g"))
    usb_a(P, F, u, 42.8)
    usb_a(P, F, u, 35.0)
# quad USB stack
for v in (62.2, 53.4, 44.6, 35.8):
    usb_a(P, F, 88.0, v)
dsub(P, F, 114.8, 58.4, "male9")
dsub(P, F, 114.8, 40.0, "male9")
dsub(P, F, 151.0, 58.4, "vga")
hdmi(P, F, 151.0, 39.6)
screw(P, "Screws", 151.0, 48.6, 1.9, sunk=True, material="screw_black")

# DC-in: 4-pin pluggable header with screw flanges, plus chassis ground screw
P.hole(rrect(176.6, 185.4, 5.6, 36.4, .4, 3), 5)
hd = box(176.8, 185.2, 5.8, 36.2, -8, 1.6, "term_green")
cut(hd, [box(177.7, 184.3, 10.6 + i * 5.2, 15.5 + i * 5.2, -6.8, 3) for i in range(4)]
    + [cyl(181, v, 1.3, -5, 3, None, 32) for v in (8.2, 33.8)])
P.add(bevel(hd, .25, 3), F)
for i in range(4):
    P.add(bevel(box(180.4, 181.6, 12.5 + i * 5.2, 13.7 + i * 5.2, -7, .4, "metal_tin"), .25, 2), F)
for v in (8.2, 33.8):
    P.add(tube(circle(181, v, 1.75, 40), circle(181, v, 1.05, 40), -4, 1.75, "metal_nickel"), F)
    P.add(lathe([(0, -3.9), (1.1, -3.9)], 181, v, "void", 32), F)
screw(P, "Screws", 181.4, 44.2, 3.1, 1.9, washer=True)

# Flex I/O bays: recessed plates in the lower strip
X = "FlexIO_Bays"
for u0, u1 in ((8.4, 79.4), (80.2, 167.0)):
    P.hole(rrect(u0, u1, 4.4, 26.8, 1.6, 6), 1.2)
pl1 = prism(rrect(8.65, 79.15, 4.65, 26.55, 1.4, 6), -1.6, -.1, "plate")
pl2 = prism(rrect(80.45, 166.75, 4.65, 26.55, 1.4, 6), -1.6, -.1, "plate")
lan_u = (95.0, 113.2, 131.4, 149.6)                          # CH4 ... CH1
cut(pl1, [box(42.6, 53.8, 10.6, 19.8, -4, 2)])
cut(pl2, [prism(rrect(u - 8.0, u + 8.0, 6.0, 19.2, .3, 2), -4, 2) for u in lan_u])
P.hole(rrect(42.2, 54.2, 10.2, 20.2, .3, 2), 5)
for u in lan_u:
    P.hole(rrect(u - 8.2, u + 8.2, 5.8, 19.4, .3, 2), 5)
P.add(bevel(pl1, .2, 3), X)
P.add(bevel(pl2, .2, 3), X)
for u, s in zip(lan_u, ("CH4", "CH3", "CH2", "CH1")):
    rj45(P, X, u, 12.6, hole=False, leds=("led_lens_a", "led_lens_g"))
    P.add(text(s, u, 22.4, 1.9, "print", w=-.1, sx=1.15), S)
rt = box(42.8, 53.6, 10.8, 19.6, -8, 0, "term_green")        # remote switch, 2-pin
cut(rt, [box(43.8 + i * 4.7, 47.9 + i * 4.7, 12, 18.4, -7, 1) for i in range(2)])
P.add(bevel(rt, .2, 2), X)
for i in range(2):
    P.add(bevel(box(45.3 + i * 4.7, 46.4 + i * 4.7, 14.6, 15.7, -7, -.8, "metal_tin"), .2, 2), X)
for u in (36.4, 60.0):
    screw(P, "Screws", u, 15.2, 2.1, 1.5, w=-.1)
for u in (13.6, 84.2, 163.0):
    screw(P, "Screws", u, 15.4 if u < 20 else 17.0, 2.3, sunk=True, material="screw_black", w=-.1)

# ---------------------------------------------------------------- printed icons
L = .28


def pr(o, w_group=S):
    P.add(o, w_group)


def arc(cx, cy, r, a0, a1, n=20):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


pr(stroke(arc(10.5, 44.3, 1.25, 125, 415), L, "print"))
pr(stroke([(10.5, 44.3), (10.5, 45.9)], L, "print"))
for dv in (-.8, .8):                                          # disk icon
    pr(stroke([(x, 36.6 + dv + (y - 36.6) * .4) for x, y in arc(23.4, 36.6, 1.15, 0 if dv > 0 else 180, 360, 18)], .22, "print"))
pr(stroke([(22.25, 35.8), (22.25, 37.4)], .22, "print"))
pr(stroke([(24.55, 35.8), (24.55, 37.4)], .22, "print"))
for r in (.7, 1.3, 1.9):                                      # line-out
    pr(stroke(arc(37.0, 51.2, r, -50, 50, 10), .22, "print"))
pr(stroke([(36.4, 51.2), (39.4, 51.2)], .22, "print"))
pr(stroke(rrect(36.7, 37.9, 38.9, 41.0, .58, 5), .22, "print", closed=True))   # mic
pr(stroke(arc(37.3, 39.4, 1.15, 180, 360, 12), .22, "print"))
pr(stroke([(37.3, 38.2), (37.3, 37.4)], .22, "print"))
pr(text("2", 48.2, 65.4, 1.8, "print"))                       # LAN group
pr(text("1", 68.2, 65.4, 1.8, "print"))
pr(stroke([(50.6, 65.4), (55.4, 65.4)], L, "print"))
pr(stroke([(61.0, 65.4), (65.8, 65.4)], L, "print"))
for x, y in ((58.2, 66.3), (56.7, 64.5), (59.7, 64.5)):
    pr(stroke([(x - .65, y - .42), (x + .65, y - .42), (x + .65, y + .42), (x - .65, y + .42)], .2, "print", closed=True))
pr(stroke([(58.2, 65.85), (58.2, 65.45)], .2, "print"))
pr(stroke([(56.7, 64.95), (56.7, 65.4), (59.7, 65.4), (59.7, 64.95)], .2, "print"))
for u, v, s in ((56.4, 42.8, "7"), (56.4, 35.0, "8"), (76.4, 42.8, "5"), (76.4, 35.0, "6"), (96.2, 62.2, "1"), (96.2, 35.8, "4")):
    pr(text(s, u, v, 1.6, "print"))
pr(stroke([(96.2, 60.2), (96.2, 37.8)], L, "print"))


def trident(x, y, k=1.0, ss=False):
    if ss:
        pr(text("SS", x - 1.9 * k, y, 1.3 * k, "print", font="arialbd.ttf"))
    pr(stroke([(x, y), (x + 4.2 * k, y)], .24, "print"))
    pr(prism([(x + 4.2 * k, y - .5 * k), (x + 5.2 * k, y), (x + 4.2 * k, y + .5 * k)], 0, .05, "print"))
    pr(cyl(x, y, .5 * k, 0, .055, "print", 20))
    pr(stroke([(x + .9 * k, y), (x + 1.8 * k, y + .95 * k), (x + 2.7 * k, y + .95 * k)], .22, "print"))
    pr(stroke([(x + 1.5 * k, y), (x + 2.3 * k, y - .95 * k), (x + 3.1 * k, y - .95 * k)], .22, "print"))
    pr(cyl(x + 2.9 * k, y + .95 * k, .34 * k, 0, .055, "print", 16))
    pr(prism(rrect(x + 2.95 * k, x + 3.6 * k, y - 1.28 * k, y - .62 * k, .02, 1), 0, .05, "print"))


trident(55.0, 29.6, 1, True)
pr(stroke([(61.6, 29.6), (68.2, 29.6), (68.2, 30.6)], L, "print"))
trident(82.6, 29.6, .9, True)
pr(stroke([(88.6, 30.6), (90.2, 28.6)], L, "print"))
trident(91.0, 29.6, .9)
pr(stroke(rrect(108.8, 115.0, 65.4, 67.6, .1, 1), .22, "print", closed=True))
pr(text("IOIOI", 111.9, 66.5, 1.35, "print", font="arialbd.ttf"))
pr(text("1", 117.2, 66.5, 1.7, "print"))
pr(stroke([(114.8, 50.6), (114.8, 49.4)], L, "print"))
pr(text("2", 114.8, 47.8, 1.6, "print"))
pr(stroke(rrect(149.6, 152.4, 65.5, 67.7, .5, 4), .24, "print", closed=True))
for x in (148.8, 153.2):
    pr(stroke([(x, 65.7), (x, 67.5)], .24, "print"))
pr(text("HDMI", 151.0, 34.6, 1.5, "print", font="arialbd.ttf"))
pr(text("9-36V", 188.4, 21, 1.7, "print", rot=math.pi / 2))
pr(text("+  -  +  -", 174.9, 21, 1.7, "print", rot=math.pi / 2))

# ================================================================ side / rear details
R = "Case_Details"
P = left                                                      # iDoor bay
left.hole(rrect(17.0, 97.0, 6.5, 27.5, .8, 4), 1.2)
left.add(bevel(prism(rrect(17.25, 96.75, 6.75, 27.25, .7, 4), -1.5, -.1, "plate"), .2, 3), R)
for u in (21.5, 92.5):
    screw(left, "Screws", u, 17, 2.0, sunk=True, material="screw_black", w=-.1)
for u, v in ((36, 37), (192.5, 37), (106, 17)):
    screw(left, "Screws", u, v, 2.4, sunk=True, material="screw_black")
for u, v in ((36, 37), (192.5, 37)):
    screw(right, "Screws", D - u, v, 2.4, sunk=True, material="screw_black")

for u in (16, 176):                                           # rear wall-mount / cable holes
    rear.hole(circle(u, 30, 5.2, 64), 2)
    rear.add(cyl(u, 30, 5.3, -2.2, -1.9, "void", 48), R)
for u, v in ((10, 14), (20, 14), (172, 14), (182, 14)):
    rear.hole(rrect(u - 3.2, u + 3.2, v - 1.4, v + 1.4, 1.39, 10), 2)
    rear.add(box(u - 3.4, u + 3.4, v - 1.6, v + 1.6, -2.2, -1.9, "void"), R)
for u in (48, 78, 114, 144):
    screw(rear, "Screws", u, 22, 2.3, sunk=True, material="screw_black")

# rating label on the right side (generic text, no real serial)
right.add(prism(rrect(52, 148, 6, 30, 1, 5), 0, .1, "label"), "Label")
K = "Label"
for s, u, v, z, f in (("ADVANTECH", 56, 26, 2.4, "arialbd.ttf"), ("Model: MIC-770", 56, 21.6, 1.8, "arial.ttf"),
                      ("Input: 9-36 VDC", 56, 18.2, 1.8, "arial.ttf"), ("S/N: 0000000000", 56, 14.8, 1.8, "arial.ttf"),
                      ("Fanless Industrial PC", 56, 11.0, 1.6, "arial.ttf")):
    right.add(text(s, u, v, z, "label_ink", font=f, align="LEFT", w=.1, depth=.03), K)
right.add(text("CE", 106, 23, 4.4, "label_ink", w=.1, depth=.03, sx=1.1), K)
right.add(text("FC", 119, 23, 4.4, "label_ink", font="arialbd.ttf", w=.1, depth=.03), K)
import random  # noqa: E402
rnd = random.Random(7)
u = 100.0
while u < 143:
    bw = rnd.choice((.3, .3, .6, .9))
    right.add(box(u, u + bw, 9.5, 16.5, .1, .13, "label_ink"), K)
    u += bw + rnd.choice((.35, .35, .7))

# ================================================================ chassis (sheet metal box)
ch = box(0, W, 0, D, 0, 43.0, "chassis")
upper = box(0, W, 0, 3.0, 42.0, 74.85, "chassis")             # front plate runs full height
md = ch.modifiers.new("u", "BOOLEAN")
md.operation, md.solver, md.object = "UNION", "EXACT", upper
bake(ch)
remove(upper)
for pn in (front, rear, left, right):
    # nested pockets overlap, so apply them in two non-overlapping passes
    shallow = [c for c in pn.cutters if max(c.dimensions) > 60]
    deep = [c for c in pn.cutters if c not in shallow]
    cut(ch, shallow)
    cut(ch, deep)
bevel(ch, .35, 3, clamp=False)
finish(ch, "Chassis")
for u in (20, W - 20):
    for v in (22, D - 22):
        bottom.add(lathe([(0, 2.4), (6.2, 2.4), (6.8, 1.9), (7.4, 0), (0, 0)], u, v, "rubber", 64), R)
bottom.add(bevel(prism(rrect(34, W - 34, 34, D - 34, 4, 8), -.2, .9, "plate"), .4, 3), R)
for u in (40, W - 40):
    for v in (40, D - 40):
        screw(bottom, "Screws", u, v, 2.4, sunk=True, material="screw_black", w=.9)

# ================================================================ heatsink
HS = "Heatsink"
base = box(.15, W - .15, 34, D - .15, 43.25, 50.5, "anodised")
finish(bevel(base, .4, 3), HS)
CX, CZ = 6.5, 13.5                                            # chamfer at the fin ends


def fin(y, t0=3.1, t1=1.7, rear_flat=False):
    b = 43.25 if rear_flat else 50.0
    prof = [(0, b), (0, H - CZ), (CX, H), (W - CX, H), (W, H - CZ), (W, b)]
    bm = bmesh.new()
    rows = []
    for s in (-1, 1):
        row = []
        for x, z in prof:
            t = t0 + (t1 - t0) * (z - 48) / (H - 48)
            yy = y + s * t / 2
            if rear_flat and s > 0:
                yy = D
            row.append(bm.verts.new((x, yy, z)))
        rows.append(row)
    bm.faces.new(rows[0])
    bm.faces.new(rows[1])
    n = len(prof)
    for i in range(n):
        bm.faces.new((rows[0][i], rows[0][(i + 1) % n], rows[1][(i + 1) % n], rows[1][i]))
    return bevel(from_bm(bm, "fin", "anodised"), .3, 3)


N = 21
PITCH = (D - 1.6 - 46.0) / (N - 1)
for i in range(N):
    finish(fin(D - 1.6 - i * PITCH, rear_flat=(i == 0)), HS)
for i in range(N):                                            # root fillets between fins
    y1 = D - 1.6 - i * PITCH - 1.5
    y0 = (D - 1.6 - (i + 1) * PITCH + 1.5) if i < N - 1 else 37.5
    r = 1.6
    for yy, s in ((y0, 1), (y1, -1)):
        pts = [(yy - s * .1, 50.4), (yy + s * r, 50.4)] + [
            (yy + s * r - s * r * math.sin(a), 50.4 + r - r * math.cos(a)) for a in np.linspace(.15, math.pi / 2, 7)] + [(yy - s * .1, 50.4 + r)]
        o = prism(pts, 0.3, W - .3, "anodised")
        o.data.transform(Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
        finish(o, HS)

# bezel: lofted so the end chamfer fades out towards the front edge
bm = bmesh.new()
rows = []
NS = 28
for k in range(NS + 1):
    f = k / NS
    y = -.2 + 37.4 * f
    z = 75.3 + (H - 75.3) * f
    q = max(0.0, (y - 3.4) / (37.2 - 3.4)) ** .6              # chamfer starts behind the front lip
    cx, cz = max(.02, CX * q), max(.05, CZ * q)
    rows.append([bm.verts.new(p) for p in ((0, y, z - cz), (cx, y, z), (W - cx, y, z), (W, y, z - cz))])
for a, b in zip(rows, rows[1:]):
    for i in range(3):
        bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
lowf = [bm.verts.new((x, 3.05, 43.25)) for x in (0, W)]
lowb = [bm.verts.new((x, 37.2, 43.25)) for x in (0, W)]
f3 = [bm.verts.new((x, 3.05, 74.9)) for x in (0, W)]
f0 = [bm.verts.new((x, -.2, 74.9)) for x in (0, W)]
bm.faces.new((rows[0][0], rows[0][1], rows[0][2], rows[0][3], f0[1], f0[0]))
bm.faces.new((f0[0], f0[1], f3[1], f3[0]))
bm.faces.new((f3[0], f3[1], lowf[1], lowf[0]))
bm.faces.new((lowf[0], lowf[1], lowb[1], lowb[0]))
bm.faces.new((lowb[0], lowb[1], rows[-1][3], rows[-1][2], rows[-1][1], rows[-1][0]))
bm.faces.new([r[0] for r in rows] + [lowb[0], lowf[0], f3[0], f0[0]])
bm.faces.new([r[3] for r in rows] + [lowb[1], lowf[1], f3[1], f0[1]])
bz = from_bm(bm, "bezel", "anodised")
cut(bz, [box(10, W - 10, 2, 20, 40, 73)])                       # clearance for the connector bodies
for p in bz.data.polygons:
    p.use_smooth = True
bz.data.set_sharp_from_angle(angle=math.radians(14))
finish(bz, "Bezel")
# side screws through the bezel (datasheet side view)
for pn, uu in ((left, D - 27), (right, 27)):
    for v in (52, 60):
        screw(pn, "Screws", uu, v, 2.1, sunk=True, material="screw_black")

# logo plate + model name, printed on the sloped bezel
slope = math.atan2(H - 75.3, 37.4)
BZ = Matrix.Translation((0, -.2, 75.3)) @ Matrix.Rotation(slope, 4, "X") @ Matrix.Translation((0, .2, 0))


def on_bezel(o):
    o.data.transform(BZ)
    return finish(o, "Logo")


LV = 23.5
on_bezel(prism([(12, LV - 4.1), (48, LV - 4.1), (48, LV + 4.1), (12, LV + 4.1)], .02, .10, "logo_plate"))
h = 2.1
on_bezel(text("AD", 14.8, LV, 4.2, "logo_white", font="ariblk.ttf", align="LEFT", w=.10, sx=1.12))
# the joined "VA" of the wordmark: a long falling stroke, then an A without a crossbar
on_bezel(prism([(22.7, LV + h), (24.1, LV + h), (26.4, LV - h), (25.0, LV - h)], .10, .15, "logo_white"))
on_bezel(prism([(26.0, LV + h), (27.4, LV + h), (29.7, LV - h), (28.2, LV - h), (26.7, LV + h * .42), (26.15, LV - .55), (25.45, LV + .8)], .10, .15, "logo_white"))
on_bezel(text("NTECH", 30.2, LV, 4.2, "logo_white", font="ariblk.ttf", align="LEFT", w=.10, sx=.92))
on_bezel(text("MIC-770", 54.5, LV, 3.6, "print_dark", font="arialbd.ttf", align="LEFT", w=.01, depth=.02, sx=1.08))

bake_ao(assemble("MIC-770"))
export(args[0])
if len(args) > 1:
    c = (.096, .115, .036)
    preview(args[1], "mic", {
        "logo": ((.035, -.05, .2), 60, (.04, .02, .075)), "hero": ((-.16, -.34, .34), 60), "front": ((.096, -.62, .06), 70, (.096, 0, .038)),
        "io_left": ((.02, -.22, .12), 50, (.05, 0, .038)), "io_right": ((.18, -.22, .12), 50, (.145, 0, .038)),
        "rear": ((.42, .56, .28), 45)}, c)
