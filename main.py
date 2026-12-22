#!/usr/bin/env python3
"""A cat working the night shift at a convenience store.

Stdlib-only procedural illustration. Running with no arguments writes a
1024x1024 PNG to $MAKEFUN_OUTPUT_DIR/entry.png (or /output/entry.png).
The drawing is deterministic: two runs produce byte-identical files.
"""
import math
import os
import struct
import zlib

W = H = 1024

# palette
NAVY = (13, 27, 55)
WALL = (255, 238, 199)
WALL2 = (255, 220, 158)
TEAL = (0, 128, 128)
TEAL_D = (0, 92, 102)
CREAM = (255, 250, 235)
INK = (31, 34, 48)
ORANGE = (245, 145, 49)
ORANGE_D = (205, 105, 28)
PINK = (255, 105, 150)
RED = (225, 45, 65)
YELLOW = (255, 205, 45)
GREEN = (55, 185, 110)
BLUE = (55, 130, 230)
PURPLE = (140, 95, 220)
WHITE = (255, 255, 255)
GREY = (150, 160, 175)


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(c)

    def rect(self, x0, y0, x1, y1, c):
        x0, x1 = max(0, int(x0)), min(self.w, int(x1))
        y0, y1 = max(0, int(y0)), min(self.h, int(y1))
        row = bytes(c) * max(0, x1 - x0)
        for y in range(y0, y1):
            i = (y * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def rrect(self, x0, y0, x1, y1, r, c):
        for y in range(int(y0), int(y1)):
            for x in range(int(x0), int(x1)):
                dx = max(x0 + r - x, 0, x - (x1 - r - 1))
                dy = max(y0 + r - y, 0, y - (y1 - r - 1))
                if dx * dx + dy * dy <= r * r:
                    self.set(x, y, c)

    def ellipse(self, cx, cy, rx, ry, c):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            for x in range(int(cx - rx), int(cx + rx) + 1):
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1:
                    self.set(x, y, c)

    def circle(self, cx, cy, r, c):
        self.ellipse(cx, cy, r, r, c)

    def poly(self, pts, c):
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            n = len(pts)
            for i in range(n):
                x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.rect(nodes[i], y, nodes[i + 1] + 1, y + 1, c)

    def line(self, x0, y0, x1, y1, width, c):
        steps = max(2, int(math.hypot(x1 - x0, y1 - y0)) * 2)
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, width / 2, c)

    def arc(self, cx, cy, r, a0, a1, width, c):
        steps = 90
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (cx + r * math.cos(a), cy + r * math.sin(a))
            if prev:
                self.line(prev[0], prev[1], p[0], p[1], width, c)
            prev = p


FONT = {
    'A': ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    'E': ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    'H': ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    'I': ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    'M': ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    'N': ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    'O': ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    'P': ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    'S': ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    'Z': ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    '0': ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    '2': ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    '3': ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    '4': ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    '$': ["00100", "01111", "10100", "01110", "00101", "11110", "00100"],
    '.': ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    ' ': ["00000"] * 7,
    '!': ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
}


def text(cv, s, x, y, scale, c):
    cx = x
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[' '])
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == '1':
                    cv.rect(cx + gx * scale, y + gy * scale,
                            cx + (gx + 1) * scale, y + (gy + 1) * scale, c)
        cx += 6 * scale
    return cx


def snack(cv, x, y, w, h, c, kind):
    cv.rrect(x, y, x + w, y + h, 8, c)
    cv.rect(x, y, x + w, y + 10, INK)
    cv.rect(x, y + h - 10, x + w, y + h, INK)
    if kind % 3 == 0:
        cv.circle(x + w // 2, y + h // 2, min(w, h) // 4, WHITE)
    elif kind % 3 == 1:
        cv.rect(x + 8, y + h // 2 - 7, x + w - 8, y + h // 2 + 7, WHITE)
    else:
        cv.poly([(x + w // 2, y + 18), (x + w - 10, y + h - 18),
                 (x + 10, y + h - 18)], WHITE)


def draw():
    cv = Canvas(W, H)
    # night wall + warm lit interior
    cv.rect(0, 0, W, H, NAVY)
    cv.rect(36, 118, 988, 760, WALL)
    cv.rect(36, 118, 988, 150, WALL2)
    # neon sign + clock
    cv.rrect(56, 28, 560, 104, 20, (20, 40, 80))
    text(cv, "OPEN 24H", 92, 42, 7, PINK)
    cv.circle(900, 66, 46, WHITE)
    cv.circle(900, 66, 46, WHITE)
    cv.arc(900, 66, 44, 0, 2 * math.pi, 6, INK)
    cv.line(900, 66, 900, 36, 7, INK)          # minute hand up
    cv.line(900, 66, 928, 66, 7, RED)          # hour hand at 3
    text(cv, "3 AM", 640, 42, 7, YELLOW)
    # shelves of snacks
    colors = [RED, YELLOW, GREEN, BLUE, PURPLE, PINK, ORANGE, TEAL]
    for si, sy in enumerate((196, 330, 464)):
        for i in range(12):
            x = 58 + i * 76
            c = colors[(i + si * 3) % len(colors)]
            if si == 0 and i % 3 == 1:  # drink bottles on the top shelf
                cv.rrect(x + 8, sy + 34, x + 50, sy + 104, 10, c)
                cv.rect(x + 21, sy + 12, x + 37, sy + 38, c)
                cv.rect(x + 19, sy, x + 39, sy + 14, INK)
                cv.rect(x + 8, sy + 62, x + 50, sy + 84, WHITE)
            elif si == 2 and i % 4 == 2:  # crinkly chip bags, bottom shelf
                cv.poly([(x + 6, sy + 104), (x + 2, sy + 22), (x + 29, sy),
                         (x + 56, sy + 22), (x + 52, sy + 104)], c)
                cv.circle(x + 29, sy + 58, 15, WHITE)
            else:
                snack(cv, x, sy, 58, 104, c, i + si)
        cv.rect(44, sy + 104, 980, sy + 120, TEAL_D)
        cv.rect(44, sy + 104, 980, sy + 110, TEAL)
        for i in range(12):  # little price tags under each item
            cv.rect(72 + i * 76, sy + 122, 102 + i * 76, sy + 134, YELLOW)
    # cat body (uniform) behind counter
    cv.ellipse(420, 760, 190, 170, TEAL)
    cv.poly([(362, 640), (478, 640), (420, 736)], CREAM)   # shirt V
    cv.line(362, 640, 420, 736, 10, TEAL_D)                 # apron straps
    cv.line(478, 640, 420, 736, 10, TEAL_D)
    cv.rrect(252, 678, 366, 724, 8, WHITE)                  # name tag, clear of the paw
    cv.rect(252, 678, 366, 690, RED)
    text(cv, "MISO", 272, 694, 4, INK)
    cv.rrect(500, 706, 566, 742, 6, TEAL_D)                 # apron pocket
    cv.line(514, 706, 514, 690, 7, YELLOW)                   # pen in pocket
    # ears
    cv.poly([(300, 430), (318, 268), (420, 372)], ORANGE)
    cv.poly([(540, 430), (522, 268), (420, 372)], ORANGE)
    cv.poly([(326, 402), (334, 316), (390, 372)], PINK)
    cv.poly([(514, 402), (506, 316), (450, 372)], PINK)
    # head
    cv.ellipse(420, 500, 168, 148, ORANGE)
    cv.ellipse(420, 556, 104, 78, (255, 220, 175))          # muzzle
    for dx in (-46, 0, 46):                                  # tabby stripes
        cv.line(420 + dx, 362, 420 + dx, 402, 13, ORANGE_D)
    # sleepy eyes (heavy lids), nose, mouth, whiskers
    cv.arc(352, 492, 34, 0.15 * math.pi, 0.85 * math.pi, 10, INK)
    cv.arc(488, 492, 34, 0.15 * math.pi, 0.85 * math.pi, 10, INK)
    cv.poly([(404, 540), (436, 540), (420, 558)], PINK)
    cv.arc(402, 556, 20, 0, math.pi, 6, INK)
    cv.arc(438, 556, 20, 0, math.pi, 6, INK)
    for sgn in (-1, 1):
        for dy in (-14, 4, 22):
            cv.line(420 + sgn * 70, 548 + dy, 420 + sgn * 176, 536 + dy * 2, 5, WHITE)
    # tiny staff cap perched between the ears (filled dome + brim)
    dome = [(420 + 84 * math.cos(math.pi + i * math.pi / 24),
             396 + 76 * math.sin(math.pi + i * math.pi / 24)) for i in range(25)]
    cv.poly(dome + [(504, 396), (336, 396)], TEAL_D)
    cv.ellipse(420, 396, 106, 17, TEAL)
    cv.circle(420, 324, 13, YELLOW)
    cv.ellipse(306, 560, 22, 12, PINK)                       # sleepy blush
    cv.ellipse(534, 560, 22, 12, PINK)
    # Zzz in a little dream bubble, clear of the shelves' colours
    cv.rrect(84, 224, 232, 338, 34, WHITE)
    cv.poly([(196, 322), (252, 372), (150, 338)], WHITE)
    text(cv, "Z", 112, 282, 6, BLUE)
    text(cv, "Z", 156, 244, 9, BLUE)
    # counter with a dark conveyor belt
    cv.rect(0, 742, W, 790, (255, 214, 150))
    cv.rrect(28, 748, 640, 786, 10, (52, 58, 78))
    for x in range(52, 630, 44):
        cv.line(x, 752, x - 12, 782, 5, (90, 98, 120))
    cv.rect(0, 790, W, H, TEAL_D)
    for x in range(60, W, 180):
        cv.rrect(x, 830, x + 130, 970, 14, TEAL)
    cv.rrect(352, 896, 672, 964, 16, YELLOW)                 # checkout sign
    text(cv, "OPEN!", 402, 908, 6, INK)
    # groceries riding the belt: milk carton, bread, noodle cup
    cv.rrect(84, 664, 140, 750, 6, WHITE)
    cv.poly([(84, 664), (112, 632), (140, 664)], BLUE)
    cv.rect(84, 700, 140, 722, BLUE)
    cv.ellipse(192, 722, 50, 28, (232, 170, 92))
    for dx in (-26, 0, 26):
        cv.line(192 + dx - 8, 706, 192 + dx + 8, 720, 6, (196, 130, 62))
    cv.poly([(392, 748), (404, 686), (456, 686), (468, 748)], PURPLE)
    cv.rect(400, 686, 460, 700, WHITE)
    # till, shifted left so the customer never covers the total
    cv.rrect(668, 596, 872, 742, 16, INK)
    cv.rrect(688, 618, 852, 686, 10, (170, 255, 205))
    text(cv, "$3.00", 706, 632, 6, INK)
    for r in range(2):
        for i in range(5):
            cv.rrect(692 + i * 32, 698 + r * 22, 716 + i * 32, 714 + r * 22, 4, GREY)
    # handheld scanner in the cat's paw, beaming at a can on the belt
    cv.line(536, 702, 648, 716, 42, ORANGE)
    cv.rrect(566, 656, 620, 746, 8, GREEN)                   # the can
    cv.rect(566, 688, 620, 706, WHITE)
    cv.circle(593, 722, 11, YELLOW)
    for spread in (-34, 0, 34):                              # scanner beams
        cv.line(636, 636, 612, 682 + spread // 2, 5, RED)
    cv.rrect(632, 602, 702, 670, 14, INK)                    # scanner head
    cv.rrect(632, 616, 652, 656, 7, RED)                     # glowing window
    cv.line(674, 666, 660, 728, 24, INK)                     # scanner handle
    cv.circle(660, 712, 27, ORANGE)                          # paw gripping it
    for dx in (-13, 13):
        cv.line(660 + dx, 694, 660 + dx, 706, 5, ORANGE_D)
    # sleepy customer at the far right, mid-yawn, clutching a coffee
    cv.ellipse(956, 760, 86, 104, (90, 70, 150))
    cv.ellipse(946, 612, 56, 62, (255, 205, 170))
    cv.arc(946, 586, 56, math.pi, 2 * math.pi, 30, (70, 50, 120))  # hood
    cv.circle(946, 540, 20, (70, 50, 120))                         # bun
    cv.arc(924, 614, 14, 0.15 * math.pi, 0.85 * math.pi, 7, INK)
    cv.arc(966, 614, 14, 0.15 * math.pi, 0.85 * math.pi, 7, INK)
    cv.ellipse(945, 654, 16, 22, (140, 60, 60))                    # yawn
    cv.rrect(896, 716, 940, 776, 7, WHITE)                         # coffee cup
    cv.rect(896, 716, 940, 730, (150, 95, 55))
    cv.ellipse(902, 752, 20, 15, (255, 205, 170))                  # hand on cup
    return cv


def write_png(cv, path):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    write_png(draw(), os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
