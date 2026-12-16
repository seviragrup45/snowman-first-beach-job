#!/usr/bin/env python3
"""Snowman on His First Beach Job: The Melting Ice Cream Seller.

Stdlib-only editorial cartoon. A huge snowman on his first day selling ice
cream at the beach: his lower body has already melted into a big puddle,
one coal eye is sliding down his cheek, his carrot nose droops, sweat
drops fly -- yet he proudly holds up a giant pink cone and insists it is
going great. Hand-rolled raster at 2x supersampling, box downsample to
1024x1024, hand-rolled PNG encoder (zlib + struct). No PIL, no network,
deterministic.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2
CW, CH = W * SS, H * SS

SKY = (64, 196, 222)
SKY_D = (36, 160, 200)
SEA = (18, 128, 190)
SEA_L = (120, 220, 240)
SAND = (252, 214, 130)
SAND_D = (232, 182, 92)
SUN = (255, 196, 32)
SUN_L = (255, 226, 110)
INK = (30, 34, 52)
SNOW = (255, 255, 255)
SNOW_SH = (196, 226, 244)
SNOW_D = (150, 198, 230)
PUDDLE = (170, 222, 248)
RED = (226, 54, 72)
RED_D = (178, 34, 54)
PINK = (255, 120, 170)
PINK_D = (232, 80, 140)
CONE = (216, 150, 74)
CONE_D = (170, 106, 44)
CARROT = (246, 120, 32)
BROWN = (110, 66, 34)
TEAL = (16, 150, 150)
WHITE = (255, 255, 255)


class Canvas:
    def __init__(self):
        self.px = bytearray(CW * CH * 3)

    def _span(self, y, x0, x1, color):
        if y < 0 or y >= CH:
            return
        x0 = max(0, x0); x1 = min(CW - 1, x1)
        if x1 < x0:
            return
        i = (y * CW + x0) * 3
        n = x1 - x0 + 1
        self.px[i:i + n * 3] = bytes(color) * n

    def rect(self, x, y, w, h, color):
        x, y, w, h = [int(round(v * SS)) for v in (x, y, w, h)]
        for yy in range(y, y + h):
            self._span(yy, x, x + w - 1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        for yy in range(int(cy - ry), int(cy + ry) + 1):
            t = (yy - cy) / ry if ry else 0
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._span(yy, int(cx - dx), int(cx + dx), color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def rrect(self, x, y, w, h, r, color):
        self.rect(x + r, y, w - 2 * r, h, color)
        self.rect(x, y + r, w, h - 2 * r, color)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.circle(cx, cy, r, color)

    def polygon(self, pts, color):
        pts = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(yy, int(nodes[i]), int(nodes[i + 1]), color)

    def line(self, x1, y1, x2, y2, width, color):
        steps = max(1, int(math.hypot(x2 - x1, y2 - y1) * 2))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, color)

    def polyline(self, pts, width, color, closed=False):
        seq = list(pts) + ([pts[0]] if closed else [])
        for a, b in zip(seq, seq[1:]):
            self.line(a[0], a[1], b[0], b[1], width, color)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color):
        steps = max(8, int(abs(a1 - a0) * 40))
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev:
                self.line(prev[0], prev[1], p[0], p[1], width, color)
            prev = p

    def rot_ellipse(self, cx, cy, rx, ry, deg, color, outline=None, ow=6):
        a = math.radians(deg)
        pts = []
        for i in range(56):
            t = 2 * math.pi * i / 56
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + ex * math.cos(a) - ey * math.sin(a),
                        cy + ex * math.sin(a) + ey * math.cos(a)))
        self.polygon(pts, color)
        if outline:
            self.polyline(pts, ow, outline, closed=True)

    def outline_ellipse(self, cx, cy, rx, ry, color, ow=6):
        self.arc(cx, cy, rx, ry, 0, 2 * math.pi, ow, color)

    def outline_rrect(self, x, y, w, h, r, color, ow=7):
        self.line(x + r, y, x + w - r, y, ow, color)
        self.line(x + r, y + h, x + w - r, y + h, ow, color)
        self.line(x, y + r, x, y + h - r, ow, color)
        self.line(x + w, y + r, x + w, y + h - r, ow, color)
        self.arc(x + r, y + r, r, r, math.pi, 1.5 * math.pi, ow, color)
        self.arc(x + w - r, y + r, r, r, 1.5 * math.pi, 2 * math.pi, ow, color)
        self.arc(x + w - r, y + h - r, r, r, 0, 0.5 * math.pi, ow, color)
        self.arc(x + r, y + h - r, r, r, 0.5 * math.pi, math.pi, ow, color)


FONT = {
    'F': ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    'I': ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    'R': ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    'S': ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    'T': ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    'D': ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    'A': ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    'Y': ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    'G': ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    'O': ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    'N': ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    'E': ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    '.': ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    ' ': ["00000"] * 7,
}


def draw_text(c, text, cx, cy, px, color):
    w = len(text) * 6 * px - px
    x0, y0 = cx - w / 2, cy - 3.5 * px
    for i, ch in enumerate(text):
        for gy, row in enumerate(FONT[ch]):
            for gx, bit in enumerate(row):
                if bit == '1':
                    c.rect(x0 + (i * 6 + gx) * px, y0 + gy * px,
                           px * 1.1, px * 1.1, color)


def drip(c, cx, cy, s, color=PUDDLE):
    c.polygon([(cx, cy - s), (cx + s * 0.62, cy + s * 0.35),
               (cx - s * 0.62, cy + s * 0.35)], color)
    c.circle(cx, cy + s * 0.35, s * 0.62, color)


def draw(c):
    # Sky, sea, sand -- tight beach, high contrast
    c.rect(0, 0, 1024, 560, SKY)
    c.rect(0, 470, 1024, 150, SEA)
    for x, y, w in [(40, 510, 150), (300, 545, 190), (640, 505, 170),
                    (830, 552, 150), (120, 578, 200), (560, 585, 180)]:
        c.rrect(x, y, w, 16, 8, SEA_L)
    c.rect(0, 620, 1024, 404, SAND)
    for x, y in [(90, 700), (880, 730), (150, 940), (920, 950), (700, 660)]:
        c.ellipse(x, y, 60, 14, SAND_D)

    # Giant sun top-right with rays, glaring down at him
    for a in range(0, 360, 30):
        r = math.radians(a)
        c.line(880 + 150 * math.cos(r), 150 + 150 * math.sin(r),
               880 + 205 * math.cos(r), 150 + 205 * math.sin(r), 22, SUN)
    c.circle(880, 150, 140, SUN)
    c.circle(880, 150, 140, SUN)
    c.outline_ellipse(880, 150, 140, 140, INK, 8)
    c.circle(838, 128, 13, INK)
    c.circle(924, 128, 13, INK)
    c.arc(880, 150, 52, 38, 0.12 * math.pi, 0.88 * math.pi, 10, INK)
    c.ellipse(806, 172, 24, 14, (255, 150, 60))
    c.ellipse(954, 172, 24, 14, (255, 150, 60))

    # Beach umbrella behind, left, striped red/white, tilted
    c.line(150, 640, 215, 300, 14, BROWN)
    for i, col in enumerate([RED, WHITE, RED, WHITE, RED, WHITE]):
        a0 = math.pi + i * math.pi / 6
        a1 = math.pi + (i + 1) * math.pi / 6
        pts = [(215, 300)]
        for k in range(9):
            a = a0 + (a1 - a0) * k / 8
            pts.append((215 + 235 * math.cos(a), 300 + 150 * math.sin(a)))
        c.polygon(pts, col)
    c.arc(215, 300, 235, 150, math.pi, 2 * math.pi, 8, INK)
    c.circle(215, 282, 14, RED)

    # ---- Melt puddle: he is already half gone ----
    c.ellipse(470, 930, 360, 78, PUDDLE)
    c.outline_ellipse(470, 930, 360, 78, SNOW_D, 7)
    c.ellipse(400, 918, 190, 40, WHITE)
    c.ellipse(640, 945, 120, 26, WHITE)
    # carrot + coal buttons already floating in the puddle edge
    c.circle(790, 920, 17, INK)
    c.circle(170, 945, 15, INK)

    # ---- Snowman body: sagging, slumping to his left ----
    c.ellipse(470, 730, 255, 215, SNOW_SH)
    c.ellipse(462, 718, 248, 208, SNOW)
    c.outline_ellipse(462, 718, 248, 208, INK, 9)
    # melt drips running down the body
    for x, y, s in [(300, 640, 34), (620, 620, 40), (540, 790, 30),
                    (350, 820, 36), (660, 760, 28)]:
        drip(c, x, y, s)
    # red vendor apron, sliding down as he melts
    c.polygon([(350, 640), (590, 625), (625, 850), (330, 865)], RED)
    c.polyline([(350, 640), (590, 625), (625, 850), (330, 865)], 8, INK,
               closed=True)
    c.rrect(415, 740, 130, 95, 16, RED_D)
    c.outline_rrect(415, 740, 130, 95, 16, INK, 6)
    # spare mini cone tucked in apron pocket
    c.polygon([(452, 745), (508, 745), (480, 812)], CONE)
    c.circle(480, 738, 34, TEAL)
    c.outline_ellipse(480, 738, 34, 34, INK, 5)
    # coal buttons peeking above apron
    c.circle(472, 600, 16, INK)

    # Stick arm raised high on the left, holding the giant cone up
    c.line(300, 660, 150, 470, 20, BROWN)
    for dx, dy in [(-38, -30), (0, -48), (38, -26)]:
        c.line(150, 470, 150 + dx, 470 + dy, 13, BROWN)
    # giant pink cone in that hand
    c.polygon([(78, 430), (228, 430), (153, 610)], CONE)
    c.polyline([(78, 430), (228, 430), (153, 610)], 8, INK, closed=True)
    for i in range(3):
        y = 478 + i * 38
        inset = 16 + i * 16
        c.line(78 + inset, y, 228 - inset, y, 6, CONE_D)
        c.line(228 - inset, y, 78 + inset + 16, y + 38, 6, CONE_D)
    c.circle(153, 392, 88, PINK)
    c.outline_ellipse(153, 392, 88, 88, INK, 8)
    c.circle(105, 350, 42, PINK)
    c.circle(205, 355, 40, PINK)
    drip(c, 110, 455, 30, PINK_D)
    drip(c, 200, 450, 24, PINK_D)
    c.circle(153, 300, 20, RED)  # cherry
    c.line(153, 285, 172, 262, 7, BROWN)

    # Other stick arm fanning himself desperately with a beach sign fan
    c.line(640, 660, 800, 560, 20, BROWN)
    for dx, dy in [(30, -34), (52, -6), (44, 26)]:
        c.line(800, 560, 800 + dx, 560 + dy, 13, BROWN)
    # round hand fan, mid-flap, motion arcs beside it
    c.circle(888, 500, 82, TEAL)
    c.outline_ellipse(888, 500, 82, 82, INK, 8)
    c.circle(888, 500, 52, WHITE)
    for a in range(0, 360, 45):
        r = math.radians(a)
        c.line(888, 500, 888 + 76 * math.cos(r), 500 + 76 * math.sin(r),
               7, WHITE)
    c.circle(888, 500, 16, RED)
    c.arc(888, 500, 104, 104, -0.5, 0.7, 9, TEAL)
    c.arc(888, 500, 126, 126, -0.4, 0.6, 9, SEA_L)

    # ---- Head: huge, tilting, sliding down ----
    c.ellipse(478, 408, 205, 190, SNOW_SH)
    c.ellipse(468, 396, 198, 184, SNOW)
    c.outline_ellipse(468, 396, 198, 184, INK, 9)
    # melt drips off the chin / cheeks
    drip(c, 320, 520, 38)
    drip(c, 620, 500, 32)
    drip(c, 470, 580, 30)
    # vendor cap, striped, slipping sideways
    c.polygon([(330, 268), (610, 232), (628, 300), (318, 338)], RED)
    c.polyline([(330, 268), (610, 232), (628, 300), (318, 338)], 8, INK,
               closed=True)
    for i in range(4):
        x = 390 + i * 62
        c.line(x, 262 - i * 8, x + 8, 330 - i * 9, 26, WHITE)
    c.ellipse(640, 318, 78, 22, RED_D)  # brim flopping down
    c.outline_ellipse(640, 318, 78, 22, INK, 6)

    # Face: one coal eye in place, the other SLIDING down his cheek
    c.circle(398, 392, 24, INK)
    c.circle(406, 384, 8, WHITE)
    c.line(548, 402, 596, 502, 10, SNOW_D)  # melt trail
    c.circle(600, 518, 24, INK)             # slid eye, low on cheek
    c.circle(608, 510, 8, WHITE)
    # raised brave brows
    c.arc(398, 352, 42, 24, 1.15 * math.pi, 1.9 * math.pi, 11, INK)
    c.arc(548, 356, 42, 24, 1.1 * math.pi, 1.85 * math.pi, 11, INK)
    # drooping carrot nose, sagging down toward the grin
    c.polygon([(438, 402), (452, 478), (590, 502)], CARROT)
    c.polyline([(438, 402), (452, 478), (590, 502)], 7, INK, closed=True)
    c.line(488, 432, 498, 478, 7, (196, 84, 18))
    c.line(528, 462, 536, 492, 7, (196, 84, 18))
    # brave wobbly grin
    c.arc(425, 492, 72, 48, 0.08 * math.pi, 0.72 * math.pi, 11, INK)
    c.ellipse(338, 482, 34, 20, PINK)
    c.ellipse(612, 448, 30, 18, PINK)
    # sweat drops flying off
    for x, y, s in [(268, 330, 30), (240, 430, 24), (700, 380, 28),
                    (728, 470, 22), (300, 250, 22)]:
        drip(c, x, y, s, SEA_L)

    # Speech bubble, big and proud
    c.polygon([(300, 150), (420, 240), (470, 140)], WHITE)
    c.polyline([(300, 150), (420, 240)], 8, INK)
    c.polyline([(470, 140), (420, 240)], 8, INK)
    c.rrect(28, 24, 620, 150, 70, WHITE)
    c.outline_rrect(28, 24, 620, 150, 70, INK, 9)
    draw_text(c, "FIRST DAY.", 338, 66, 8, INK)
    draw_text(c, "GOING GREAT.", 338, 130, 8, RED_D)


def downsample(c):
    out = bytearray(W * H * 3)
    src = c.px
    for y in range(H):
        r0 = (2 * y) * CW * 3
        r1 = (2 * y + 1) * CW * 3
        o = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x; i1 = r1 + 6 * x; j = o + 3 * x
            out[j] = (src[i0] + src[i0 + 3] + src[i1] + src[i1 + 3]) >> 2
            out[j + 1] = (src[i0 + 1] + src[i0 + 4] + src[i1 + 1] + src[i1 + 4]) >> 2
            out[j + 2] = (src[i0 + 2] + src[i0 + 5] + src[i1 + 2] + src[i1 + 5]) >> 2
    return bytes(out)


def png_bytes(rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    c = Canvas()
    draw(c)
    data = png_bytes(downsample(c))
    assert len(data) <= 1024 * 1024, "entry.png exceeds 1 MiB gate"
    written = []
    for path in ("/output/entry.png", "entry.png"):
        try:
            d = os.path.dirname(path)
            if d:
                os.makedirs(d, exist_ok=True)
            with open(path, "wb") as f:
                f.write(data)
            written.append(path)
        except OSError as e:
            print(f"skip {path}: {e}")
    print(f"entry.png {W}x{H} {len(data)} bytes -> {', '.join(written)}")


if __name__ == "__main__":
    main()
