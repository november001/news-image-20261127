#!/usr/bin/env python3
"""Sum up 27 November 2026 world news in one 1024x1024 PNG.

Standard library only. No network, no randomness, no timestamps: every run
produces identical bytes. All news content is static data in this file.

Style: a minimalist illustrated poster. One large flat illustration of the
Strait of Hormuz, a short caption, four small line-drawn story marks, and a
two-rule footer of other news. Limited palette, generous white space.
"""
import math
import os
import struct
import zlib

W = 1024
H = 1024

PAPER = (250, 248, 244)
INK = (28, 34, 46)
MUTED = (146, 152, 164)
ACCENT = (198, 60, 48)
SAND = (232, 221, 200)
WATER = (228, 235, 241)
LINE = (208, 213, 222)
WHITE = (255, 255, 255)
GREY = (176, 182, 194)

# ---------------------------------------------------------------------------
# 5x7 bitmap font (uppercase, digits, a few punctuation marks). '#' = pixel.
# ---------------------------------------------------------------------------
FONT = {
    "A": [" ### ", "#   #", "#   #", "#####", "#   #", "#   #", "#   #"],
    "B": ["#### ", "#   #", "#   #", "#### ", "#   #", "#   #", "#### "],
    "C": [" ### ", "#   #", "#    ", "#    ", "#    ", "#   #", " ### "],
    "D": ["#### ", "#   #", "#   #", "#   #", "#   #", "#   #", "#### "],
    "E": ["#####", "#    ", "#    ", "#### ", "#    ", "#    ", "#####"],
    "F": ["#####", "#    ", "#    ", "#### ", "#    ", "#    ", "#    "],
    "G": [" ### ", "#   #", "#    ", "# ###", "#   #", "#   #", " ####"],
    "H": ["#   #", "#   #", "#   #", "#####", "#   #", "#   #", "#   #"],
    "I": [" ### ", "  #  ", "  #  ", "  #  ", "  #  ", "  #  ", " ### "],
    "J": ["  ###", "   # ", "   # ", "   # ", "   # ", "#  # ", " ##  "],
    "K": ["#   #", "#  # ", "# #  ", "##   ", "# #  ", "#  # ", "#   #"],
    "L": ["#    ", "#    ", "#    ", "#    ", "#    ", "#    ", "#####"],
    "M": ["#   #", "## ##", "# # #", "# # #", "#   #", "#   #", "#   #"],
    "N": ["#   #", "##  #", "# # #", "#  ##", "#   #", "#   #", "#   #"],
    "O": [" ### ", "#   #", "#   #", "#   #", "#   #", "#   #", " ### "],
    "P": ["#### ", "#   #", "#   #", "#### ", "#    ", "#    ", "#    "],
    "Q": [" ### ", "#   #", "#   #", "#   #", "# # #", "#  # ", " ## #"],
    "R": ["#### ", "#   #", "#   #", "#### ", "# #  ", "#  # ", "#   #"],
    "S": [" ####", "#    ", "#    ", " ### ", "    #", "    #", "#### "],
    "T": ["#####", "  #  ", "  #  ", "  #  ", "  #  ", "  #  ", "  #  "],
    "U": ["#   #", "#   #", "#   #", "#   #", "#   #", "#   #", " ### "],
    "V": ["#   #", "#   #", "#   #", "#   #", "#   #", " # # ", "  #  "],
    "W": ["#   #", "#   #", "#   #", "# # #", "# # #", "## ##", "#   #"],
    "X": ["#   #", "#   #", " # # ", "  #  ", " # # ", "#   #", "#   #"],
    "Y": ["#   #", "#   #", " # # ", "  #  ", "  #  ", "  #  ", "  #  "],
    "Z": ["#####", "    #", "   # ", "  #  ", " #   ", "#    ", "#####"],
    "0": [" ### ", "#   #", "#  ##", "# # #", "##  #", "#   #", " ### "],
    "1": ["  #  ", " ##  ", "  #  ", "  #  ", "  #  ", "  #  ", " ### "],
    "2": [" ### ", "#   #", "    #", "   # ", "  #  ", " #   ", "#####"],
    "3": ["#####", "   # ", "  #  ", "   # ", "    #", "#   #", " ### "],
    "4": ["   # ", "  ## ", " # # ", "#  # ", "#####", "   # ", "   # "],
    "5": ["#####", "#    ", "#### ", "    #", "    #", "#   #", " ### "],
    "6": ["  ## ", " #   ", "#    ", "#### ", "#   #", "#   #", " ### "],
    "7": ["#####", "    #", "   # ", "  #  ", " #   ", " #   ", " #   "],
    "8": [" ### ", "#   #", "#   #", " ### ", "#   #", "#   #", " ### "],
    "9": [" ### ", "#   #", "#   #", " ####", "    #", "   # ", " ##  "],
    "-": ["     ", "     ", "     ", "#####", "     ", "     ", "     "],
    "+": ["     ", "  #  ", "  #  ", "#####", "  #  ", "  #  ", "     "],
    ",": ["     ", "     ", "     ", "     ", "  ## ", "  #  ", " #   "],
    ".": ["     ", "     ", "     ", "     ", "     ", "  ## ", "  ## "],
    ":": ["     ", "  ## ", "  ## ", "     ", "  ## ", "  ## ", "     "],
    "!": ["  #  ", "  #  ", "  #  ", "  #  ", "  #  ", "     ", "  #  "],
    "=": ["     ", "     ", "#####", "     ", "#####", "     ", "     "],
    " ": ["     ", "     ", "     ", "     ", "     ", "     ", "     "],
}


class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bytes(bg) * (w * h))

    def put(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(c)

    def rect(self, x0, y0, x1, y1, c):
        x0, y0 = max(0, int(round(x0))), max(0, int(round(y0)))
        x1, y1 = min(self.w, int(round(x1))), min(self.h, int(round(y1)))
        if x0 >= x1 or y0 >= y1:
            return
        row = bytes(c) * (x1 - x0)
        for y in range(y0, y1):
            i = (y * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def circle(self, cx, cy, r, c):
        for y in range(int(math.floor(cy - r)), int(math.ceil(cy + r)) + 1):
            for x in range(int(math.floor(cx - r)), int(math.ceil(cx + r)) + 1):
                if (x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2 <= r * r:
                    self.put(x, y, c)

    def polygon(self, pts, c):
        n = len(pts)
        ys = [p[1] for p in pts]
        y_lo = max(0, int(math.floor(min(ys))))
        y_hi = min(self.h - 1, int(math.ceil(max(ys))))
        for y in range(y_lo, y_hi + 1):
            py = y + 0.5
            hits = []
            for k in range(n):
                x1, y1 = pts[k]
                x2, y2 = pts[(k + 1) % n]
                if (y1 <= py) != (y2 <= py):
                    hits.append(x1 + (py - y1) * (x2 - x1) / (y2 - y1))
            hits.sort()
            for a, b in zip(hits[0::2], hits[1::2]):
                for x in range(math.ceil(a - 0.5), math.floor(b - 0.5) + 1):
                    self.put(x, y, c)

    def stroke(self, pts, c, t=2):
        for a, b in zip(pts[:-1], pts[1:]):
            self.line(a[0], a[1], b[0], b[1], c, t)

    def line(self, x0, y0, x1, y1, c, t=2):
        steps = max(1, int(max(abs(x1 - x0), abs(y1 - y0)) * 2))
        for i in range(steps + 1):
            u = i / steps
            self.circle(x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, t / 2.0, c)

    def dashed(self, x0, y0, x1, y1, c, t=2, dash=10, gap=8):
        length = math.hypot(x1 - x0, y1 - y0)
        if length == 0:
            return
        ux, uy = (x1 - x0) / length, (y1 - y0) / length
        pos = 0.0
        while pos < length:
            end = min(pos + dash, length)
            self.line(x0 + ux * pos, y0 + uy * pos,
                      x0 + ux * end, y0 + uy * end, c, t)
            pos += dash + gap

    def star(self, cx, cy, r_out, r_in, n, c):
        pts = []
        for k in range(n * 2):
            ang = -math.pi / 2 + k * math.pi / n
            r = r_out if k % 2 == 0 else r_in
            pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
        self.polygon(pts, c)

    def text(self, x, y, s, c, scale=1):
        for ch in s:
            glyph = FONT.get(ch, FONT[" "])
            for r, row in enumerate(glyph):
                for col, bit in enumerate(row):
                    if bit == "#":
                        self.rect(x + col * scale, y + r * scale,
                                  x + (col + 1) * scale, y + (r + 1) * scale, c)
            x += 6 * scale

    def text_center(self, cx, y, s, c, scale=1):
        width = len(s) * 6 * scale - scale
        self.text(cx - width // 2, y, s, c, scale)


def catmull(pts, steps=14):
    """Smooth a coarse polyline into a dense one (Catmull-Rom)."""
    out = []
    for i in range(len(pts) - 1):
        p0 = pts[max(0, i - 1)]
        p1 = pts[i]
        p2 = pts[i + 1]
        p3 = pts[min(len(pts) - 1, i + 2)]
        for s in range(steps):
            t = s / float(steps)
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t
                       + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                       + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t
                       + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                       + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((x, y))
    out.append(pts[-1])
    return out


# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
def draw_header(cv):
    cv.text_center(W // 2, 62, "WORLD NEWS IN ONE IMAGE", MUTED, 2)
    cv.text_center(W // 2, 94, "27 NOVEMBER 2026", INK, 5)
    cv.rect(W // 2 - 32, 156, W // 2 + 32, 160, ACCENT)


# ---------------------------------------------------------------------------
# Hero illustration: the Strait of Hormuz
# ---------------------------------------------------------------------------
def draw_hero(cv):
    hx0, hy0, hx1, hy1 = 64, 226, 960, 604
    cv.rect(hx0, hy0, hx1, hy1, WATER)

    iran_coast = catmull([(64, 340), (170, 306), (300, 292), (430, 302),
                          (540, 326), (650, 348), (780, 370), (960, 390)])
    iran = [(hx0, hy0), (hx1, hy0)] + list(reversed(iran_coast))
    cv.polygon(iran, SAND)
    cv.stroke(iran_coast, INK, 2)

    oman_coast = catmull([(64, 470), (200, 480), (340, 490), (440, 500),
                          (500, 488), (546, 466), (590, 472), (660, 488),
                          (790, 500), (960, 508)])
    oman = list(oman_coast) + [(hx1, hy1), (hx0, hy1)]
    cv.polygon(oman, SAND)
    cv.stroke(oman_coast, INK, 2)

    cv.text(96, 262, "IRAN", MUTED, 2)
    cv.text(466, 440, "HORMUZ", GREY, 2)
    cv.text(806, 540, "OMAN", MUTED, 2)

    # The closure.
    cv.dashed(600, 330, 596, 478, ACCENT, 3, 9, 8)
    cv.line(584, 384, 612, 416, ACCENT, 4)
    cv.line(584, 416, 612, 384, ACCENT, 4)

    # A small tanker, stopped inside the Gulf.
    cv.polygon([(196, 428), (322, 428), (322, 412), (306, 405),
                (212, 405), (196, 416)], INK)
    cv.rect(214, 416, 316, 421, PAPER)
    cv.rect(276, 388, 312, 412, INK)
    cv.rect(282, 394, 304, 402, PAPER)
    cv.rect(284, 372, 296, 388, INK)
    cv.rect(284, 378, 296, 383, ACCENT)
    cv.line(220, 405, 220, 390, INK, 2)
    cv.circle(290, 362, 3, GREY)
    cv.circle(280, 352, 4, GREY)
    cv.circle(292, 344, 3, GREY)

    # Mine strike at the bow.
    cv.star(192, 436, 17, 7, 8, ACCENT)

    cv.text_center(W // 2, 626, "IRAN KEEPS THE STRAIT SHUT, THE US BLOCKADE HOLDS",
                   INK, 2)
    cv.text_center(W // 2, 652, "A TANKER STRUCK A MINE IN THE GULF OF OMAN",
                   MUTED, 2)


# ---------------------------------------------------------------------------
# Four small story marks
# ---------------------------------------------------------------------------
def icon_ukraine(cv, cx, cy):
    for dx in (-16, 0):
        cv.line(cx + dx - 10, cy + 26, cx + dx, cy - 20, INK, 2)
        cv.line(cx + dx + 10, cy + 26, cx + dx, cy - 20, INK, 2)
        cv.line(cx + dx - 6, cy + 4, cx + dx + 6, cy + 4, INK, 1)
    cv.dashed(cx + 2, cy + 12, cx + 30, cy - 14, ACCENT, 2, 5, 5)
    cv.line(cx + 30, cy - 22, cx + 40, cy - 12, INK, 2)
    cv.line(cx + 30, cy - 12, cx + 40, cy - 22, INK, 2)


def icon_nz(cv, cx, cy):
    n = 21
    for k in range(n):
        theta = math.pi - k * math.pi / (n - 1)
        x = cx + 32 * math.cos(theta)
        y = cy + 14 - 30 * math.sin(theta)
        if k < 12:
            col = GREY
        elif k < 14:
            col = ACCENT
        else:
            col = INK
        cv.circle(x, y, 4, col)
    theta = math.pi - 14 * math.pi / (n - 1) + math.pi / (2 * (n - 1))
    cv.line(cx + 38 * math.cos(theta), cy + 14 - 36 * math.sin(theta),
            cx + 46 * math.cos(theta), cy + 14 - 44 * math.sin(theta), INK, 2)


def icon_gulf(cv, cx, cy):
    base = cy + 26
    cv.rect(cx - 28, base, cx + 30, base + 3, INK)
    for dx, h in ((-20, 24), (-7, 32), (6, 20)):
        cv.rect(cx + dx, base - h, cx + dx + 8, base, INK)
    cv.polygon([(cx + 10, base - 32), (cx + 17, base - 32),
                (cx + 13.5, base - 46)], ACCENT)
    cv.circle(cx + 13, base - 52, 3, GREY)
    cv.circle(cx + 7, base - 58, 4, GREY)


def icon_market(cv, cx, cy):
    pts = [(cx - 28, cy + 22), (cx - 12, cy + 6), (cx + 2, cy + 14),
           (cx + 20, cy - 12), (cx + 30, cy - 20)]
    cv.stroke(pts, INK, 2)
    cv.line(cx + 30, cy - 20, cx + 18, cy - 20, INK, 2)
    cv.line(cx + 30, cy - 20, cx + 30, cy - 8, INK, 2)
    cv.circle(cx + 20, cy - 12, 3, ACCENT)


def draw_marks(cv):
    cv.rect(64, 692, 960, 693, LINE)
    cols = (168, 392, 616, 840)
    labels = ("UKRAINE: LASER", "NZ: 65-58", "GULF: REFINERY HIT",
              "OIL NEAR 95 USD")
    icons = (icon_ukraine, icon_nz, icon_gulf, icon_market)
    for cx, label, icon in zip(cols, labels, icons):
        icon(cv, cx, 762)
        cv.text_center(cx, 812, label, INK, 2)


# ---------------------------------------------------------------------------
# Footer
# ---------------------------------------------------------------------------
def draw_footer(cv):
    cv.rect(64, 862, 960, 863, LINE)
    cv.text_center(W // 2, 884, "EU BUDGET TALKS FAIL - KUWAIT DRONE KILLS 2",
                   MUTED, 2)
    cv.text_center(W // 2, 910, "AFP HACKED - JAMAICA REACH THE WORLD CUP",
                   MUTED, 2)
    cv.text_center(W // 2, 936, "TRUMP: VICTORY IN IRAN IS AT HAND",
                   MUTED, 2)


# ---------------------------------------------------------------------------
# PNG writer
# ---------------------------------------------------------------------------
def png_bytes(w, h, px):
    stride = w * 3
    raw = bytearray()
    for y in range(h):
        raw.append(0)  # filter type: None
        raw += px[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body
                + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)  # 8-bit RGB
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def build():
    cv = Canvas(W, H, PAPER)
    draw_header(cv)
    draw_hero(cv)
    draw_marks(cv)
    draw_footer(cv)
    return png_bytes(W, H, cv.px)


def write_output(data):
    """Write to /output/entry.png; fall back to ./output/entry.png."""
    for path in ("/output/entry.png", os.path.join("output", "entry.png")):
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as f:
                f.write(data)
            return path
        except OSError:
            continue
    raise SystemExit("could not write entry.png")


if __name__ == "__main__":
    written = write_output(build())
    print("wrote", written)