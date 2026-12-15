"""Teltonika RUT956. Port positions follow the maker's dimension drawing (mm).
Axes: X = width (0..109.6), Y = depth (0..100, ports at the front), Z = up (0..50.1).
Run: blender -b --factory-startup -P rut956.py -- <out.glb> [preview_dir]
The underside label carries dummy values only.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *  # noqa: F401,F403,E402

args = sys.argv[sys.argv.index("--") + 1:]
reset()
W, D, H = 109.6, 100.0, 50.1
PF = 10.5                                                     # panel face is set back from the lug tips

g1 = grain_image("grain_plastic", low=.03, high=.16, strength=.9, seed=5)
g2 = grain_image("grain_anodised", low=.05, high=.4, strength=.5, seed=9)
mat("plastic", (.017, .017, .018), rough=.52, grain=g1, grain_amt=.7)
mat("bumper", (.014, .014, .015), rough=.42, grain=g1, grain_amt=.12)
mat("aluminium", (.02, .02, .022), metal=.45, rough=.42, grain=g2, grain_amt=.5)
mat("plastic_black", (.011, .011, .012), rough=.4)
mat("plastic_port", (.021, .023, .028), rough=.55)
mat("emboss", (.05, .05, .052), rough=.42)
mat("void", (.002, .002, .002), rough=1)
mat("metal_tin", (.72, .69, .62), metal=1, rough=.3)
mat("metal_nickel", (.80, .76, .68), metal=1, rough=.24)
mat("screw_black", (.03, .03, .032), metal=.7, rough=.38)
mat("gold", (.93, .66, .27), metal=1, rough=.25)
mat("ptfe", (.82, .8, .74), rough=.5)
mat("laser", (.56, .57, .58), rough=.6)
mat("sticker", (.021, .022, .024), rough=.48)
mat("sticker_blue", (.006, .075, .36), rough=.45)
mat("sticker_white", (.82, .83, .85), rough=.5)
mat("led_off", (.03, .035, .03), rough=.3)
mat("led_green", (.25, .9, .05), rough=.3, emit=(.28, 1, .04), emit_strength=3)

XZ = frame((0, 0, 0), (1, 0, 0), (0, -1, 0))                 # u = x, v = z, w = -y
XY = frame((0, 0, 0), (1, 0, 0), (0, 0, 1))
YZ = frame((0, 0, 0), (0, 1, 0), (1, 0, 0))
TURN = Matrix.Translation((W / 2, D / 2, 0)) @ Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Translation((-W / 2, -D / 2, 0))


def put(o, m):
    o.data.transform(m)
    return o


front = Panel(frame((0, PF, 0), (1, 0, 0), (0, -1, 0)))
rear = Panel(frame((W, D - PF, 0), (-1, 0, 0), (0, 1, 0)))
under = Panel(frame((W, 0, 2.2), (-1, 0, 0), (0, 0, -1)))     # u runs -x, v runs towards the rear
topp = Panel(frame((0, 0, 48.0), (1, 0, 0), (0, 0, 1)))

# ================================================================ extruded aluminium body
B = "Housing"
bx0, bx1 = 2.05, W - 2.05
body = put(tube(rrect(bx0, bx1, 2.2, 48.0, 6.5, 14), rrect(bx0 + 3.6, bx1 - 3.6, 5.8, 44.4, 3, 14), -86.5, -13.5, "aluminium"), XZ)
cs = []
ya, yb = 10, 90
mid = 25.1
for s in (-1, 1):
    x0, x1 = (bx0 - 1, bx0) if s < 0 else (bx1, bx1 + 1)
    for dz, hw, dp in ((0, 1.4, 2.6), (7, .42, .7), (-7, .42, .7), (11.3, .42, .7), (-11.3, .42, .7)):
        cs.append(box(x0 - (0 if s < 0 else dp), x1 + (dp if s < 0 else 0), ya, yb, mid + dz - hw, mid + dz + hw))
for du, hw, dp in ((0, 1.5, 2.2), (14.5, .4, .55), (-14.5, .4, .55), (41.1, .35, .4), (-41.1, .35, .4)):
    cs.append(box(W / 2 + du - hw, W / 2 + du + hw, ya, yb, 1, 2.2 + dp))
for du in (-41.8, 41.8, -46.0, 46.0):
    cs.append(box(W / 2 + du - .35, W / 2 + du + .35, ya, yb, 48 - .4, 49))
cut(body, cs)
finish(bevel(body, .14, 2, 30, clamp=True), B)


# ================================================================ end caps with corner bumpers
def end_cap(turn):
    ring = put(tube(rrect(0, W, 0, H, 7.6, 16), rrect(2.5, W - 2.5, 2.5, H - 2.5, 5.4, 16), -15.4, 0, "bumper"), XZ)
    m = W
    t = fillet([(21.5, 10.2), (16.0, 1.6), (10.5, -2), (m - 10.5, -2), (m - 16.0, 1.6), (m - 21.5, 10.2)], (3.2, 3.6, 0, 0, 3.6, 3.2))
    b = fillet([(34.5, 10.2), (29.5, 1.6), (24, -2), (m - 24, -2), (m - 29.5, 1.6), (m - 34.5, 10.2)], (3.2, 3.6, 0, 0, 3.6, 3.2))
    cut(ring, [put(prism(t, 40, 60), XY), put(prism(b, -10, 10), XY)])
    sd = fillet([(10.2, 14.2), (1.6, 9.2), (-2, 6), (-2, H - 6), (1.6, H - 9.2), (10.2, H - 14.2)], (3, 3.6, 0, 0, 3.6, 3))
    cut(ring, [put(prism(sd, -10, 20), YZ), put(prism(sd, W - 20, W + 10), YZ)])
    cut(ring, [put(prism(rrect(x, x + 8.4, 3.6, 8.0, 2.19, 10), -5, 10), XY) for x in (19.6, W - 28.0)])
    # gentle outward draft towards the tips, as moulded
    for v in ring.data.vertices:
        f = max(0, (11 - v.co.y) / 11) ** 1.6
        v.co.x += (W / 2 - v.co.x) / (W / 2) * 1.1 * f
        v.co.z += (H / 2 - v.co.z) / (H / 2) * .9 * f
    bevel(ring, .55, 4, 30, clamp=True)
    parts = [ring]
    for x in (28.4, 39.0, 49.5, 60.1, 70.6, 81.2):
        parts.append(bevel(box(x - 3, x + 3, 9.3, 12.6, 47.4, H + .25, "bumper"), .3, 3))
    for x in (43.5, W / 2, W - 43.5):
        parts.append(bevel(box(x - 3, x + 3, 9.3, 12.6, -.2, 2.7, "bumper"), .3, 3))
    for x0, x1 in ((-.2, 2.7), (W - 2.7, W + .2)):
        parts.append(bevel(box(x0, x1, 9.3, 12.6, 21.2, 28.9, "bumper"), .3, 3))
    for x in (23.8, W - 23.8):                                # raised lips around the mounting slots
        parts.append(bevel(put(tube(rrect(x - 5.2, x + 5.2, 2.7, 8.9, 3.05, 10), rrect(x - 4.3, x + 4.3, 3.6, 8.0, 2.19, 10), 2.1, 3.1, "bumper"), XY), .25, 2))
    for p in parts:
        if turn:
            p.data.transform(TURN)
        finish(p, "Cap_Rear" if turn else "Cap_Front")


end_cap(False)
end_cap(True)

# ================================================================ front panel
F, T = "Ports_Front", "Markings"
P = front
P.hole(rrect(20.0, 82.0, 31.4, 43.7, .2, 2), 5)
for u in (27.8, 43.2, 58.8, 74.2):
    rj45(P, F, u, 37.55, shielded=False, flip=True, body="plastic_port", hole=False)
for u, s, on in ((23.2, "LAN1", 1), (38.5, "LAN2", 0), (54.2, "LAN3", 0), (69.5, "WAN", 0)):
    led(P, F, u, 29.6, "led_green" if on else "led_off")
    P.add(text(s, u + 1.3, 29.6, 1.75, "emboss", font="arialbd.ttf", align="LEFT", depth=.14), T)

terminal(P, F, 14.0, 21.7, 14.0, 21.6, 2, 2, out=.25)        # 4-pin power socket with latch
P.hole(rrect(16.0, 19.7, 21.8, 25.2, .2, 2), 4)
P.add(bevel(tube(rrect(16.1, 19.6, 21.7, 25.1, .3, 3), rrect(16.8, 18.9, 22.3, 24.4, .2, 3), -3.5, .25, "plastic_black"), .12, 2), F)
P.add(box(16.6, 19.1, 22.1, 24.6, -3.4, -3, "void"), F)
led(P, F, 13.4, 11.6, "led_off")
P.add(text("PWR", 14.8, 11.6, 1.75, "emboss", font="arialbd.ttf", align="LEFT", depth=.14), T)

dsub(P, F, 42.4, 19.9, "female9", plate=True, length=5.2)
P.add(text("RS232", 42.4, 11.4, 1.75, "emboss", font="arialbd.ttf", depth=.14), T)
terminal(P, F, 62.7, 81.9, 13.6, 28.6, 5, 2, pin="metal_nickel")
P.add(text("I/O", 72.3, 11.4, 1.75, "emboss", font="arialbd.ttf", depth=.14), T)
terminal(P, F, 85.1, 96.7, 31.4, 42.4, 3, 2, pin="metal_nickel")
P.add(text("RS485", 90.9, 29.4, 1.75, "emboss", font="arialbd.ttf", depth=.14), T)
for i, u in enumerate((85.1, 88.6, 90.6, 92.6, 94.6, 96.6)):
    led(P, F, u, 11.9, "led_green")
    if i:
        P.add(rects([(u - .55, u + .55, 13.4, 13.6 + i * 1.15)], 0, .14, "emboss"), T)
P.add(stroke([(85.1, 13.3), (85.1, 16.4)], .3, "emboss", depth=.14), T)
for r in (.9, 1.6):
    for a0, a1 in ((-50, 50), (130, 230)):
        P.add(stroke([(85.1 + r * math.cos(math.radians(a0 + (a1 - a0) * i / 8)), 16.4 + r * math.sin(math.radians(a0 + (a1 - a0) * i / 8)))
                      for i in range(9)], .26, "emboss", depth=.14), T)

# ================================================================ rear panel
R = "Ports_Rear"
P = rear
for u, v, rp, s in ((14.2, 32, 0, "MOBILE"), (54.8, 32, 0, "GPS"), (95.4, 32, 0, "MOBILE"), (37.2, 14.2, 1, "WiFi"), (72.4, 14.2, 1, "WiFi")):
    sma(P, R, u, v, rp=bool(rp))
    P.add(text(s, u, v - 5.6, 1.6, "emboss", font="arialbd.ttf", depth=.14), T)
for u0, s in ((22.2, "SIM1"), (63.4, "SIM2")):
    P.hole(rrect(u0, u0 + 20.3, 26.3, 29.9, .25, 3), 4)
    tray = prism(rrect(u0 + .2, u0 + 20.1, 26.5, 29.7, .2, 3), -3, -.15, "plastic_black")
    cut(tray, [prism(rrect(u0 + 6.6, u0 + 13.7, 27.0, 29.2, .3, 3), -.7, 1)])
    P.add(bevel(tray, .15, 2), R)
    P.add(text("SIM", u0 + 10.15, 28.1, 1.2, "emboss", font="arialbd.ttf", w=-.7, depth=.14), T)
    P.add(text(s, u0 + 10.15, 24.4, 1.6, "emboss", font="arialbd.ttf", depth=.14), T)
for u in (45.6, 86.8):                                        # SIM eject buttons
    P.hole(circle(u, 28.6, 1.25, 32), 4)
    P.add(lathe([(0, -.4), (.8, -.4), (1.1, -.6), (1.1, -3), (0, -3)], u, 28.6, "plastic_black", 32), R)
usb_a(P, R, 16.15, 17.6, tongue="plastic_black")
P.add(text("USB", 16.15, 12.4, 1.6, "emboss", font="arialbd.ttf", depth=.14), T)
P.hole(rrect(53.9, 55.5, 14.7, 16.2, .2, 3), 4)
P.add(box(53.8, 55.6, 14.6, 16.3, -2.6, -2.3, "void"), R)
P.add(text("RESET", 54.7, 11.9, 1.6, "emboss", font="arialbd.ttf", depth=.14), T)
P.hole(rrect(51.3, 58.1, 8.4, 9.4, .45, 5), 4)
P.add(box(51.2, 58.2, 8.3, 9.5, -2.6, -2.2, "void"), R)
P.add(cyl(54.7, 8.9, .35, -2.2, -.4, "metal_nickel", 20), R)
for u in (8.3, W - 8.3):
    for v in (7.2, H - 7.2):
        screw(P, "Screws", u, v, 2.7, 1.3, material="screw_black")

for pn, nm in ((front, "Panel_Front"), (rear, "Panel_Rear")):
    pl = prism(rrect(2.2, W - 2.2, 2.2, H - 2.2, 5.6, 16), -2.6, 0, "plastic")
    pl.data.transform(pn.m)
    cut(pl, pn.cutters)
    finish(bevel(pl, .12, 2, 32, clamp=False), nm)

# ================================================================ top label
L = "Label_Top"
P = topp
lx0, lx1, ly0, ly1 = 15.2, W - 15.2, 15.9, 84.1
P.add(prism(rrect(lx0, lx1, ly0 + 13.6, ly1, (.02, .02, .8, .8), 5), 0, .08, "sticker"), L)
P.add(prism(rrect(lx0, lx1, ly0, ly0 + 13.6, (.8, .8, .02, .02), 5), 0, .08, "sticker_blue"), L)


def t(s, u, v, size, font="arial.ttf", align="LEFT", **k):
    P.add(text(s, u, v, size, "sticker_white", font=font, align=align, w=.08, depth=.03, **k), L)


x0, x1 = lx0 + 3.4, lx1 - 3.4
t("MAIN ANTENNA", x0, 79.6, 1.5)
t("AUX ANTENNA", x1, 79.6, 1.5, align="RIGHT")
P.add(rects([(lx0, lx1, 76.75, 76.95)], .08, .11, "sticker_white"), L)
for k in range(3):                                            # chevron mark
    xx = x0 + .2 + k * 1.35
    P.add(stroke([(xx + 2.1, 72.3), (xx, 70.2), (xx + 2.1, 68.1)], .42, "sticker_white", w=.08, depth=.03), L)
for k in range(3):
    for j, yy in enumerate((72.55, 67.85)):
        xx = x0 + 3.0 + k * 1.35
        P.add(prism([(xx - .62, yy), (xx, yy - .62), (xx + .62, yy), (xx, yy + .62)], .08, .115, "sticker_white"), L)
t("TELTONIKA", x0 + 6.2, 70.2, 2.5, font="ariblk.ttf", shear=.22, sx=.97)
P.add(rects([(x0 + 26.2, x0 + 26.5, 68.6, 71.8)], .08, .11, "sticker_white"), L)
t("Networks", x0 + 28.4, 70.2, 2.5, font="arialbd.ttf", sx=.92)
t("Made in Lithuania", x1, 72.2, 1.5, font="arialbd.ttf", align="RIGHT")
for i, s in enumerate(("TELTONIKA NETWORKS UAB", "K. Barsausko st. 66", "LT-51436 Kaunas, Lithuania")):
    t(s, x1, 69.9 - i * 1.95, 1.2, align="RIGHT")
t("RUT956", x0 - .2, 38.2, 7.4, font="arialnb.ttf" if os.path.exists(FONT_DIR + "arialnb.ttf") else "arialbd.ttf", sx=.95)
yb = ly0 + 6.2
t("(9-30V) +", x0 + 7.2, yb + 1.3, 1.35, align="RIGHT")
t("INPUT", x0 + 7.2, yb - 1.3, 1.35, align="RIGHT")
t("- (GND)", x0 + 15.2, yb + 1.3, 1.35)
t("OUTPUT", x0 + 15.2, yb - 1.3, 1.35)
for i in range(2):
    for j in range(2):
        cx, cy = x0 + 9.9 + i * 2.6, yb - 1.3 + j * 2.6
        P.add(stroke([(cx - 1.05, cy - 1.05), (cx + 1.05, cy - 1.05), (cx + 1.05, cy + 1.05), (cx - 1.05, cy + 1.05)], .2, "sticker_white", w=.08, depth=.03, closed=True), L)
        P.add(cyl(cx, cy, .5, .08, .112, "sticker_white", 20), L)
P.add(stroke([(x0 + 10.4, yb + 2.5), (x0 + 10.4, yb + 3.7), (x0 + 12.0, yb + 3.7), (x0 + 12.0, yb + 2.5)], .2, "sticker_white", w=.08, depth=.03), L)
t("Default IP: 192.168.1.1", x1, yb, 1.5, align="RIGHT")

# ================================================================ underside laser markings (dummy data)
L2 = "Label_Underside"
P = under
Q = math.pi / 2


def lz(s, u, v, size, font="consolab.ttf", align="LEFT", **k):
    P.add(text(s, u, v, size, "laser", font=font, align=align, rot=Q, depth=.03, **k), L2)


def ln(pts, w=.28, closed=False):
    P.add(stroke(pts, w, "laser", depth=.03, closed=closed), L2)


c = 19.5
ln(circle(c, 25, 2.9, 40), .32, True)
lz("E24", c, 25, 1.9, font="arialbd.ttf", align="CENTER")
lz("10 R - 00 0000", c, 29.2, 2.3, font="arialnb.ttf" if os.path.exists(FONT_DIR + "arialnb.ttf") else "arialbd.ttf")
lz("UK", c - .4, 50.5, 2.9, font="arialbd.ttf")
lz("CA", c + 3.1, 50.5, 2.9, font="arialbd.ttf")
ln([(c + .6 + 2.7 * math.cos(math.radians(a)), 63 + 2.7 * math.sin(math.radians(a))) for a in range(-60, 241, 12)], .42)
ln([(c - .9, 61.6), (c + .6, 64.6), (c + 2.1, 61.6)], .42)
for k, v0 in enumerate((24.2, 28.9)):                         # CE, drawn from arcs
    ln([(29.2 + 2.6 * math.cos(math.radians(a)), v0 + 2.6 + 2.6 * math.sin(math.radians(a))) for a in range(0, -181, -12)], .6)
ln([(29.2, 29.2), (29.2, 31.0)], .6)
lz("EAC", 29.2, 36.4, 4.2, font="arialnb.ttf" if os.path.exists(FONT_DIR + "arialnb.ttf") else "arialbd.ttf")
b0, bc = 47.0, 29.0                                           # crossed-out bin
ln([(bc - 1.8, b0), (bc + 1.5, b0 + .5), (bc + 1.5, b0 + 2.9), (bc - 1.8, b0 + 3.4)], .3, True)
ln([(bc - 2.4, b0 - .6), (bc + 2.2, b0 + 4)], .3)
ln([(bc - 2.4, b0 + 4), (bc + 2.2, b0 - .6)], .3)
P.add(rects([(bc + 2.9, bc + 3.6, b0 - .2, b0 + 3.6)], 0, .03, "laser"), L2)
ln([(26.2, 54), (32.6, 54), (32.6, 73), (26.2, 73)], .3, True)
lz("ETA-00/0000-XXXX", 28.2, 63.5, 1.5, align="CENTER")
lz("SAMPLE", 30.7, 63.5, 1.5, align="CENTER")

u0 = 72.0
lz("SERIAL", u0, 20, 1.35)
lz("0000000000", u0, 51, 1.35, align="RIGHT")
rnd = random.Random(956)
bars, v = [], 20.0
while v < 50.5:
    bw = rnd.choice((.28, .28, .55, .85))
    bars.append((u0 + 1.3, u0 + 5.0, v, min(v + bw, 51)))
    v += bw + rnd.choice((.3, .3, .6))
P.add(rects(bars, 0, .03, "laser"), L2)
for i, (a, b) in enumerate((("IMEI", "000000000000000"), ("LAN MAC", "000000000000"), ("WIFI SSID", "RUT956_XXXX"),
                            ("WIFI PASSWORD", "XXXXXXXX"), ("USERNAME", "admin"), ("PASSWORD", "XXXXXXXX"))):
    lz(a, u0 + 6.7 + i * 2.15, 20, 1.35)
    lz(b, u0 + 6.7 + i * 2.15, 51, 1.35, align="RIGHT")
lz("BATCH NO:", u0, 56, 1.35)
lz("000", u0, 77.5, 1.35, align="RIGHT")
n = 33                                                        # decorative pattern: deliberately not a readable QR code
px = 21.0 / n
grid = [[rnd.random() < .5 for _ in range(n)] for _ in range(n)]
for oy, ox in ((0, 0), (0, n - 7), (n - 7, 0)):
    for i in range(-1, 8):
        for j in range(-1, 8):
            if 0 <= oy + i < n and 0 <= ox + j < n:
                inside = 0 <= i < 7 and 0 <= j < 7
                grid[oy + i][ox + j] = inside and (i in (0, 6) or j in (0, 6) or (2 <= i <= 4 and 2 <= j <= 4))
cells = []
for i, row in enumerate(grid):
    j = 0
    while j < n:
        if row[j]:
            k = j
            while k < n and row[k]:
                k += 1
            cells.append((u0 + 1.4 + i * px, u0 + 1.4 + (i + 1) * px, 56 + j * px, 56 + k * px))
            j = k
        else:
            j += 1
P.add(rects(cells, 0, .03, "laser"), L2)

bake_ao(assemble("RUT956"))
export(args[0])
if len(args) > 1:
    m = .0548
    preview(args[1], "rut", {
        "hero": ((-.09, -.21, .2), 60), "front": ((m, -.34, .04), 70, (m, 0, .025)),
        "front_close": ((.1, -.12, .07), 60, (.058, .01, .025)),
        "rear": ((.15, .33, .12), 60), "under": ((.03, -.17, -.22), 60, (m, .05, 0)), "top": ((m, .049, .4), 80, (m, .05, 0))}, (m, .05, .025))
