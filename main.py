#!/usr/bin/env python3
"""The cat who definitely didn't touch the sofa.

Draws one flat storybook scene with stdlib only: an orange cat sitting
upright beside a wrecked sofa, wearing its most innocent face while the
cushion keeps a cat-shaped dent, claw marks, fur and stuffing as evidence.
Rendered at 2x and box-downscaled for smooth edges, written as PNG.
"""
import math
import os
import struct
import zlib

W, H, SS = 1024, 768, 2


class Canvas:
    def __init__(self, w, h, ss):
        self.w, self.h, self.ss = w * ss, h * ss, ss
        self.px = bytearray(self.w * self.h * 3)

    def _blend(self, x, y, color, a):
        if x < 0 or y < 0 or x >= self.w or y >= self.h:
            return
        i = (y * self.w + x) * 3
        if a >= 255:
            self.px[i:i + 3] = bytes(color)
        else:
            inv = 255 - a
            self.px[i] = (color[0] * a + self.px[i] * inv) // 255
            self.px[i + 1] = (color[1] * a + self.px[i + 1] * inv) // 255
            self.px[i + 2] = (color[2] * a + self.px[i + 2] * inv) // 255

    def rect(self, x, y, w, h, color, a=255):
        s = self.ss
        for yy in range(int(y * s), int((y + h) * s)):
            for xx in range(int(x * s), int((x + w) * s)):
                self._blend(xx, yy, color, a)

    def rrect(self, x, y, w, h, r, color, a=255):
        s = self.ss
        for yy in range(int(y * s), int((y + h) * s)):
            for xx in range(int(x * s), int((x + w) * s)):
                cx = min(max(xx / s, x + r), x + w - r)
                cy = min(max(yy / s, y + r), y + h - r)
                if (xx / s - cx) ** 2 + (yy / s - cy) ** 2 <= r * r:
                    self._blend(xx, yy, color, a)

    def ellipse(self, cx, cy, rx, ry, color, a=255, rot=0.0):
        s = self.ss
        rad = math.hypot(rx, ry)
        cosr, sinr = math.cos(rot), math.sin(rot)
        for yy in range(int((cy - rad) * s), int((cy + rad) * s) + 1):
            for xx in range(int((cx - rad) * s), int((cx + rad) * s) + 1):
                dx, dy = xx / s - cx, yy / s - cy
                u = dx * cosr + dy * sinr
                v = -dx * sinr + dy * cosr
                if (u / rx) ** 2 + (v / ry) ** 2 <= 1.0:
                    self._blend(xx, yy, color, a)

    def circle(self, cx, cy, r, color, a=255):
        self.ellipse(cx, cy, r, r, color, a)

    def poly(self, pts, color, a=255):
        s = self.ss
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys) * s), int(max(ys) * s) + 1):
            y = yy / s
            nodes = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                for xx in range(int(nodes[i] * s), int(nodes[i + 1] * s) + 1):
                    self._blend(xx, yy, color, a)

    def line(self, x1, y1, x2, y2, w, color, a=255):
        s = self.ss
        r = w / 2
        dx, dy = x2 - x1, y2 - y1
        length2 = dx * dx + dy * dy or 1.0
        for yy in range(int((min(y1, y2) - r) * s), int((max(y1, y2) + r) * s) + 1):
            for xx in range(int((min(x1, x2) - r) * s), int((max(x1, x2) + r) * s) + 1):
                px, py = xx / s, yy / s
                t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / length2))
                if (px - (x1 + t * dx)) ** 2 + (py - (y1 + t * dy)) ** 2 <= r * r:
                    self._blend(xx, yy, color, a)

    def curve(self, pts, w, color, a=255):
        for i in range(len(pts) - 1):
            self.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], w, color, a)

    def arc(self, cx, cy, rx, ry, start, end, w, color, a=255):
        steps = max(12, int(abs(end - start) * 24))
        pts = [(cx + rx * math.cos(start + (end - start) * i / steps),
                cy + ry * math.sin(start + (end - start) * i / steps))
               for i in range(steps + 1)]
        self.curve(pts, w, color, a)

    def downscale_png_rows(self):
        s = self.ss
        rows = []
        for y in range(self.h // s):
            row = bytearray()
            for x in range(self.w // s):
                for ch in range(3):
                    total = 0
                    for dy in range(s):
                        base = ((y * s + dy) * self.w + x * s) * 3 + ch
                        for dx in range(s):
                            total += self.px[base + dx * 3]
                    row.append(total // (s * s))
            rows.append(bytes(row))
        return rows


def write_png(path, canvas):
    rows = canvas.downscale_png_rows()
    raw = b"".join(b"\x00" + row for row in rows)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


# palette
WALL = (246, 231, 205)
WALL_SHADE = (238, 216, 182)
FLOOR = (196, 140, 96)
FLOOR_LINE = (172, 116, 76)
RUG = (176, 74, 74)
RUG_RING = (222, 164, 110)
SOFA = (47, 122, 116)
SOFA_DARK = (34, 96, 92)
SOFA_LIGHT = (76, 152, 142)
DENT = (38, 104, 100)
SCRATCH = (214, 240, 228)
STUFFING = (252, 248, 236)
MUSTARD = (232, 172, 66)
MUSTARD_DARK = (198, 138, 44)
CAT = (240, 150, 62)
CAT_DARK = (205, 108, 38)
CAT_CREAM = (255, 238, 214)
INK = (52, 38, 34)
PINK = (244, 150, 150)
GOLD = (246, 196, 76)
WOOD_DARK = (110, 72, 46)


def fur_tuft(c, x, y, scale=1.0, flip=1):
    """A wispy flattened puff of shed orange fur."""
    c.ellipse(x, y, 14 * scale, 5.5 * scale, CAT, 220, 0.12 * flip)
    for dy, ln in ((-4, 19), (0, 24), (4, 18)):
        pts = [(x + (t - 0.5) * 2 * ln * scale,
                y + dy * scale - 3 * scale * math.sin(t * math.pi))
               for t in (0.0, 0.25, 0.5, 0.75, 1.0)]
        c.curve(pts, 3.0 * scale, CAT)


def claw_marks(c, x, y, length=74, tilt=0.35, count=4, color=SCRATCH, w=6):
    """A set of pale parallel gouges, slightly curved."""
    for i in range(count):
        ox = i * 17
        pts = [(x + ox + tilt * t * length, y + t * length + 7 * math.sin(t * 3.1))
               for t in (0.0, 0.33, 0.66, 1.0)]
        c.curve(pts, w, color)
        c.curve([(px + 3, py + 2) for px, py in pts], 2.5, SOFA_DARK, 90)


def feather(c, x, y, rot=0.6, scale=1.0):
    cosr, sinr = math.cos(rot), math.sin(rot)
    c.ellipse(x, y, 26 * scale, 10 * scale, STUFFING, 255, rot)
    c.line(x - 28 * scale * cosr, y - 28 * scale * sinr,
           x + 30 * scale * cosr, y + 30 * scale * sinr, 3, (214, 202, 178))
    for t in (-0.55, -0.2, 0.15, 0.5):
        bx, by = x + t * 40 * scale * cosr, y + t * 40 * scale * sinr
        c.line(bx, by, bx - 8 * scale * sinr, by + 8 * scale * cosr,
               2, (222, 210, 188))


def draw_room(c):
    c.rect(0, 0, W, 560, WALL)
    c.rect(0, 520, W, 48, WALL_SHADE)          # skirting shadow band
    c.rect(0, 560, W, H - 560, FLOOR)
    for i in range(6):                          # floor planks
        c.line(0, 592 + i * 34, W, 584 + i * 34, 3, FLOOR_LINE, 130)
    for x in (140, 420, 700, 920):
        c.line(x, 560, x - 46, H, 3, FLOOR_LINE, 90)
    # rug
    c.ellipse(470, 686, 430, 66, RUG)
    c.ellipse(470, 686, 392, 54, RUG_RING)
    c.ellipse(470, 686, 356, 44, RUG)
    # crooked picture frame on the wall (someone brushed past it)
    c.poly([(196, 78), (372, 104), (356, 238), (180, 212)], WOOD_DARK)
    c.poly([(212, 96), (356, 118), (344, 220), (198, 198)], (178, 216, 220))
    c.circle(258, 140, 24, GOLD)                # painted sun
    c.poly([(198, 198), (262, 152), (312, 196), (344, 220)], (116, 168, 118))
    c.poly([(262, 152), (344, 220), (198, 198)], (96, 150, 104), 160)
    # wall clock, also slightly askew
    c.circle(806, 128, 52, WOOD_DARK)
    c.circle(806, 128, 43, STUFFING)
    c.line(806, 128, 806, 98, 6, INK)
    c.line(806, 128, 832, 140, 6, INK)
    c.circle(806, 128, 6, RUG)


def draw_sofa(c):
    # soft shadow
    c.ellipse(392, 648, 330, 34, (140, 92, 60), 120)
    # legs
    for x in (128, 626):
        c.poly([(x, 596), (x + 26, 596), (x + 20, 648), (x + 4, 648)], WOOD_DARK)
    # backrest
    c.rrect(104, 252, 576, 252, 52, SOFA)
    c.rrect(104, 252, 576, 60, 30, SOFA_LIGHT, 120)
    # back cushions
    c.rrect(140, 286, 238, 196, 38, SOFA_LIGHT)
    c.rrect(402, 286, 238, 196, 38, SOFA_LIGHT)
    c.rrect(140, 286, 238, 196, 38, SOFA_DARK, 60)
    # buttons
    for bx in (200, 259, 318, 462, 521, 580):
        for by in (346, 416):
            c.circle(bx, by, 7, SOFA_DARK)
    # seat cushions
    c.rrect(132, 470, 256, 104, 30, (62, 138, 130))
    c.rrect(396, 470, 256, 104, 30, (62, 138, 130))
    c.line(392, 478, 392, 566, 6, SOFA_DARK)
    # arms
    c.rrect(66, 372, 104, 232, 44, SOFA)
    c.rrect(614, 372, 104, 232, 44, SOFA)
    c.ellipse(118, 384, 52, 34, SOFA_LIGHT)
    c.ellipse(666, 384, 52, 34, SOFA_LIGHT)
    c.rrect(66, 560, 652, 52, 20, SOFA_DARK)    # base rail

    # --- the evidence ---
    # cat-shaped dent pressed into the right seat cushion
    c.ellipse(524, 532, 96, 40, DENT)           # body hollow
    c.circle(452, 512, 34, DENT)                # head hollow
    c.poly([(430, 492), (436, 462), (454, 484)], DENT)   # ear hollows
    c.poly([(456, 484), (476, 464), (480, 494)], DENT)
    c.arc(606, 540, 44, 26, -0.4, 2.4, 17, DENT)          # tail hollow
    # rim light + creases so it reads as a pressed-in hollow, not a cat
    c.arc(524, 530, 100, 43, 0.08 * math.pi, 0.92 * math.pi, 6, SOFA_LIGHT, 200)
    c.arc(524, 526, 100, 43, 1.08 * math.pi, 1.92 * math.pi, 5, SOFA_DARK, 150)
    c.arc(452, 514, 38, 34, 0.1 * math.pi, 0.9 * math.pi, 5, SOFA_LIGHT, 180)
    for dx in (-58, -18, 24, 62):
        c.line(524 + dx, 506, 524 + dx + 10, 548, 3.5, SOFA_DARK, 110)
    fur_tuft(c, 500, 534, 0.9)
    fur_tuft(c, 566, 520, 0.75)
    # claw gouges: right arm, back cushion, left arm
    claw_marks(c, 628, 428, 96, 0.30, 4)
    claw_marks(c, 452, 306, 66, 0.42, 4)
    claw_marks(c, 84, 452, 78, -0.28, 3)
    claw_marks(c, 168, 492, 52, 0.5, 3)
    # torn seam on the right arm with stuffing bursting out
    c.poly([(700, 500), (724, 528), (698, 556), (682, 526)], SOFA_DARK)
    for (x, y, r) in ((706, 512, 20), (724, 534, 17), (700, 546, 15), (688, 522, 13)):
        c.circle(x, y, r, STUFFING)
    feather(c, 742, 586, 0.5, 0.9)
    feather(c, 300, 612, -0.4, 0.8)
    # fur everywhere: cushions, arms, floor trail toward the cat
    for (x, y, s) in ((238, 452, 1.1), (330, 520, 0.9), (586, 452, 1.0),
                      (118, 396, 0.9), (660, 592, 1.0), (470, 596, 0.8),
                      (742, 640, 1.0), (812, 668, 0.85), (206, 600, 0.9)):
        fur_tuft(c, x, y, s)
    # toppled cushion on the floor, clawed, stuffing escaping
    c.ellipse(318, 682, 128, 22, (140, 92, 60), 110)
    c.poly([(222, 620), (406, 590), (454, 674), (270, 714)], MUSTARD_DARK)
    c.poly([(214, 606), (398, 576), (446, 660), (262, 700)], MUSTARD)
    c.poly([(214, 606), (398, 576), (416, 612), (238, 646)], MUSTARD_DARK, 130)
    c.curve([(238, 618), (392, 592), (424, 650), (276, 684), (238, 618)],
            4, MUSTARD_DARK, 170)                       # stitched inner border
    c.circle(332, 638, 8, MUSTARD_DARK)                 # cushion button
    claw_marks(c, 282, 604, 58, 0.45, 4, (255, 240, 205), 6)
    for (x, y, r) in ((428, 646, 16), (448, 664, 13), (414, 668, 12)):
        c.circle(x, y, r, STUFFING)
    fur_tuft(c, 352, 668, 1.0)


def draw_cat(c):
    cx = 856
    c.ellipse(cx, 692, 108, 24, (140, 92, 60), 120)      # shadow
    # tail curled neatly around the front, striped
    c.arc(cx, 640, 104, 52, 0.05 * math.pi, 0.98 * math.pi, 34, CAT)
    for ang in (0.22, 0.42, 0.62, 0.82):
        tx = cx + 104 * math.cos(ang * math.pi)
        ty = 640 + 52 * math.sin(ang * math.pi)
        c.line(tx, ty - 15, tx, ty + 15, 9, CAT_DARK)
    c.ellipse(cx - 102, 648, 17, 14, CAT_CREAM)           # tail tip
    # sitting body: a tidy pear
    c.ellipse(cx, 572, 88, 112, CAT)
    c.ellipse(cx, 606, 52, 76, CAT_CREAM)                 # chest/belly
    for side in (-1, 1):                                  # flank stripes
        for yy in (516, 552, 588):
            pts = [(cx + side * (84 - 16 * math.sin(t * math.pi)),
                    yy - 13 + 26 * t) for t in (0.0, 0.25, 0.5, 0.75, 1.0)]
            c.curve(pts, 8, CAT_DARK)
    # front legs straight down, paws together like a statue
    for side in (-1, 1):
        c.rrect(cx + side * 34 - 17, 566, 34, 104, 16, CAT)
        c.ellipse(cx + side * 34, 676, 26, 15, CAT_CREAM)
        for toe in (-9, 0, 9):
            c.line(cx + side * 34 + toe, 666, cx + side * 34 + toe, 682, 3, CAT_DARK)
    # head
    hy = 408
    for side in (-1, 1):                                  # ears
        c.poly([(cx + side * 62, hy - 52), (cx + side * 88, hy - 128),
                (cx + side * 14, hy - 84)], CAT)
        c.poly([(cx + side * 58, hy - 64), (cx + side * 76, hy - 112),
                (cx + side * 30, hy - 82)], PINK)
    c.circle(cx, hy, 88, CAT)
    for dx in (-34, 0, 34):                               # forehead stripes
        c.line(cx + dx, hy - 84, cx + dx, hy - 52, 9, CAT_DARK)
    c.ellipse(cx, hy + 40, 52, 36, CAT_CREAM)             # muzzle
    # the face of complete innocence: huge eyes gazing up and away
    for side in (-1, 1):
        ex = cx + side * 36
        c.ellipse(ex, hy - 6, 21, 26, (255, 255, 255))
        c.circle(ex + 8, hy - 16, 10, INK)                # pupils up-right,
        c.circle(ex + 11, hy - 20, 3.5, (255, 255, 255))  # away from the sofa
        c.arc(ex, hy - 40, 22, 12, 1.15 * math.pi, 1.85 * math.pi, 6, CAT_DARK)
    c.poly([(cx - 9, hy + 26), (cx + 9, hy + 26), (cx, hy + 38)], (226, 110, 120))
    c.arc(cx - 12, hy + 38, 12, 9, 0.1 * math.pi, 0.9 * math.pi, 4.5, INK)
    c.arc(cx + 12, hy + 38, 12, 9, 0.1 * math.pi, 0.9 * math.pi, 4.5, INK)
    for side in (-1, 1):                                  # blush + whiskers
        c.ellipse(cx + side * 62, hy + 30, 16, 10, PINK, 150)
        for i, dy in enumerate((-6, 4, 14)):
            c.line(cx + side * 44, hy + 30 + dy,
                   cx + side * 118, hy + 18 + dy * 2, 3, (255, 250, 240))
    # a halo, because of course
    c.arc(cx, hy - 128, 52, 15, 0, 2 * math.pi, 9, GOLD)
    c.arc(cx, hy - 128, 52, 15, 0, 2 * math.pi, 3, (255, 226, 150))
    # one feather stuck on its head, unnoticed
    feather(c, cx - 58, hy - 92, -0.9, 0.85)
    fur_tuft(c, cx - 96, 690, 0.8)


def main():
    canvas = Canvas(W, H, SS)
    draw_room(canvas)
    draw_sofa(canvas)
    draw_cat(canvas)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or (
        "/output" if os.path.isdir("/output") else "output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), canvas)


if __name__ == "__main__":
    main()
