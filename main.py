#!/usr/bin/env python3
"""Sum up 27 November 2026 world news in one 1024x1024 PNG.

Standard library only. No network, no randomness, no timestamps: every run
produces identical bytes. All news content is static data in this file.

Style: a newspaper front page - condensed masthead, region chips, a simplified
world map with numbered markers, seven drawn story cards with REPORTED / CLAIM
/ ONGOING labels, a numbers panel, fifteen numbered briefs and a method note.
"""
import math
import os
import struct
import zlib

W = 1024
H = 1024

CREAM = (246, 243, 236)
PAPER = (255, 253, 249)
INK = (24, 30, 42)
NAVY = (16, 30, 52)
MUTED = (120, 126, 138)
RULE = (206, 198, 184)
RED = (168, 42, 40)
GREEN = (30, 112, 62)
BLUE = (40, 92, 168)
AMBER = (150, 96, 32)
SAND = (228, 214, 184)
WATER = (208, 224, 232)
GRID = (222, 236, 242)
GREY = (150, 156, 168)

REGION = {
    "EUROPE": (30, 64, 140),
    "MIDDLE EAST": (150, 44, 38),
    "ASIA": (156, 94, 40),
    "AMERICAS": (94, 54, 140),
    "AFRICA": (34, 110, 62),
    "WORLD": (70, 76, 88),
}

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
    "'": ["  #  ", "  #  ", " #   ", "     ", "     ", "     ", "     "],
    "?": [" ### ", "#   #", "    #", "   # ", "  #  ", "     ", "  #  "],
    "\u00b7": ["     ", "     ", "  ## ", "  ## ", "     ", "     ", "     "],
    " ": ["     ", "     ", "     ", "     ", "     ", "     ", "     "],
}

# 3x5 digits, used inside the small map markers.
MINI = {
    "0": ["###", "#.#", "#.#", "#.#", "###"],
    "1": [".#.", "##.", ".#.", ".#.", "###"],
    "2": ["###", "..#", "###", "#..", "###"],
    "3": ["###", "..#", ".##", "..#", "###"],
    "4": ["#.#", "#.#", "###", "..#", "..#"],
    "5": ["###", "#..", "###", "..#", "###"],
    "6": ["###", "#..", "###", "#.#", "###"],
    "7": ["###", "..#", "..#", ".#.", ".#."],
    "8": ["###", "#.#", "###", "#.#", "###"],
    "9": ["###", "#.#", "###", "..#", "###"],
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

    def line(self, x0, y0, x1, y1, c, t=2):
        steps = max(1, int(max(abs(x1 - x0), abs(y1 - y0)) * 2))
        for i in range(steps + 1):
            u = i / steps
            self.circle(x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, t / 2.0, c)

    def dashed(self, x0, y0, x1, y1, c, t=2, dash=6, gap=4):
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

    def text(self, x, y, s, c, scale=1):
        for ch in s.upper():
            glyph = FONT.get(ch, FONT[" "])
            for r, row in enumerate(glyph):
                for col, bit in enumerate(row):
                    if bit == "#":
                        self.rect(x + col * scale, y + r * scale,
                                  x + (col + 1) * scale, y + (r + 1) * scale, c)
            x += 6 * scale

    def text2(self, x, y, s, c, sx, sy):
        for ch in s.upper():
            glyph = FONT.get(ch, FONT[" "])
            for r, row in enumerate(glyph):
                for col, bit in enumerate(row):
                    if bit == "#":
                        self.rect(x + col * sx, y + r * sy,
                                  x + (col + 1) * sx, y + (r + 1) * sy, c)
            x += 6 * sx

    def mini(self, x, y, s, c):
        for ch in s:
            glyph = MINI.get(ch, MINI["0"])
            for r, row in enumerate(glyph):
                for col, bit in enumerate(row):
                    if bit == "#":
                        self.rect(x + col, y + r, x + col + 1, y + r + 1, c)
            x += 4

    def text_center(self, cx, y, s, c, scale=1):
        width = len(s) * 6 * scale - scale
        self.text(cx - width // 2, y, s, c, scale)

    def text2_center(self, cx, y, s, c, sx, sy):
        width = len(s) * 6 * sx - sx
        self.text2(cx - width // 2, y, s, c, sx, sy)

    def wrap(self, s, cols, max_lines):
        words = s.split()
        lines, cur = [], ""
        for wd in words:
            test = wd if not cur else cur + " " + wd
            if len(test) <= cols:
                cur = test
            else:
                if cur:
                    lines.append(cur)
                cur = wd
                if len(lines) == max_lines:
                    break
        if cur and len(lines) < max_lines:
            lines.append(cur)
        return lines[:max_lines]


def pill(cv, x, y, label, bg, fg=PAPER, scale=1):
    w = len(label) * 6 * scale + 12
    h = 7 * scale + 8
    cv.rect(x, y, x + w, y + h, bg)
    cv.text(x + 6, y + 4, label, fg, scale)
    return w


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


# ---------------------------------------------------------------------------
# Simplified world map. Coastlines are coarse polygons in lon/lat degrees.
# ---------------------------------------------------------------------------
MX0, MY0, MX1, MY1 = 17, 178, 1007, 438
LON0, LON1 = -180.0, 180.0
LAT0, LAT1 = 84.0, -58.0

LAND = [
    # North America
    [(-168, 66), (-166, 60), (-158, 57), (-150, 59), (-140, 60), (-132, 55),
     (-125, 49), (-124, 42), (-120, 34), (-114, 30), (-110, 24), (-105, 21),
     (-97, 17), (-92, 15), (-84, 10), (-79, 9), (-83, 10), (-87, 16),
     (-88, 21), (-94, 18), (-97, 26), (-94, 29), (-89, 29), (-84, 30),
     (-81, 25), (-80, 32), (-75, 35), (-70, 42), (-66, 45), (-60, 47),
     (-56, 52), (-64, 60), (-78, 62), (-95, 68), (-110, 69), (-125, 70),
     (-140, 70), (-155, 71), (-168, 66)],
    # Greenland
    [(-45, 60), (-30, 68), (-22, 70), (-25, 78), (-35, 83), (-55, 82),
     (-62, 76), (-58, 68), (-50, 62), (-45, 60)],
    # South America
    [(-81, 0), (-79, -4), (-75, -14), (-70, -18), (-70, -30), (-73, -42),
     (-75, -52), (-68, -55), (-65, -48), (-62, -40), (-57, -35), (-53, -34),
     (-48, -25), (-40, -22), (-35, -8), (-40, -3), (-50, 0), (-52, 4),
     (-60, 8), (-70, 11), (-77, 8), (-81, 0)],
    # Africa
    [(-17, 15), (-17, 21), (-10, 27), (0, 32), (10, 37), (20, 32), (32, 31),
     (35, 24), (43, 12), (51, 12), (48, 2), (41, -2), (40, -10), (35, -20),
     (32, -26), (25, -34), (18, -34), (12, -18), (9, -2), (5, 5), (-5, 5),
     (-10, 7), (-17, 15)],
    # Eurasia
    [(-6, 36), (-9, 37), (-9, 43), (-2, 43), (-1, 46), (-4, 48), (0, 49),
     (2, 51), (4, 52), (8, 54), (10, 57), (13, 55), (19, 55), (21, 56),
     (24, 60), (30, 60), (28, 65), (22, 70), (30, 70), (45, 68), (60, 70),
     (75, 73), (90, 75), (105, 77), (120, 73), (135, 72), (150, 70),
     (165, 68), (178, 66), (170, 60), (160, 55), (155, 50), (142, 46),
     (135, 43), (130, 42), (127, 38), (122, 32), (120, 25), (110, 20),
     (105, 10), (103, 1), (99, 8), (94, 16), (90, 22), (86, 21), (80, 15),
     (77, 8), (72, 20), (68, 24), (62, 25), (57, 25), (52, 28), (48, 30),
     (44, 37), (38, 37), (36, 36), (33, 36), (30, 36), (27, 37), (26, 39),
     (27, 40), (28, 41), (26, 41), (23, 40), (20, 40), (19, 42), (16, 43),
     (14, 45), (12, 44), (8, 44), (3, 43), (3, 42), (0, 39), (-2, 36),
     (-6, 36)],
    # Italy
    [(10, 45), (12, 46), (13, 45), (14, 42), (16, 40), (18, 40), (17, 38),
     (15, 38), (14, 40), (12, 42), (10, 44), (10, 45)],
    # Arabia
    [(34, 29), (35, 22), (43, 12), (52, 16), (57, 23), (50, 29), (43, 30),
     (34, 29)],
    # Australia
    [(114, -22), (114, -34), (118, -35), (129, -32), (138, -35), (146, -39),
     (150, -37), (153, -28), (146, -19), (142, -11), (136, -12), (130, -11),
     (126, -14), (122, -17), (114, -22)],
    # New Zealand
    [(173, -35), (178, -38), (174, -41), (171, -44), (167, -46), (172, -41),
     (170, -37), (173, -35)],
    # Japan
    [(130, 32), (135, 34), (140, 36), (142, 40), (145, 44), (141, 45),
     (138, 37), (133, 34), (130, 32)],
    # British Isles
    [(-5, 50), (-5, 55), (-3, 58), (0, 54), (1, 51), (-5, 50)],
    [(-10, 52), (-6, 55), (-6, 52), (-10, 52)],
    # Madagascar
    [(44, -16), (50, -15), (48, -25), (44, -22), (44, -16)],
    # Indonesia and New Guinea
    [(95, 5), (106, -6), (102, -6), (95, 3), (95, 5)],
    [(109, 2), (118, 5), (117, -4), (110, -3), (109, 2)],
    [(105, -6), (114, -8), (114, -9), (105, -7)],
    [(131, -1), (141, -3), (150, -7), (147, -9), (138, -6), (131, -2),
     (131, -1)],
    # Philippines and Iceland
    [(120, 18), (124, 14), (126, 8), (122, 6), (120, 12), (120, 18)],
    [(-24, 65), (-14, 66), (-14, 63), (-22, 63), (-24, 65)],
]

# id, lon, lat, region, card? (True = drawn as a card)
STORIES = [
    (1, 47.5, 29.3, "MIDDLE EAST", True),
    (2, 56.5, 26.6, "MIDDLE EAST", True),
    (3, 4.4, 50.8, "EUROPE", True),
    (4, 30.5, 50.4, "EUROPE", True),
    (5, 24.7, 59.4, "EUROPE", True),
    (6, 30.0, 27.0, "AFRICA", True),
    (7, -80.2, 25.8, "AMERICAS", True),
    (8, 20.5, 44.8, "EUROPE", False),
    (9, 2.3, 48.9, "EUROPE", False),
    (10, -75.5, 35.2, "AMERICAS", False),
    (11, 44.0, 15.4, "MIDDLE EAST", False),
    (12, 73.1, 33.7, "ASIA", False),
    (13, 32.9, 39.9, "MIDDLE EAST", False),
    (14, 44.4, 33.3, "MIDDLE EAST", False),
    (15, -73.9, 40.7, "WORLD", False),
    (16, 100.5, 13.8, "ASIA", False),
    (17, 34.1, 45.3, "EUROPE", False),
    (18, -75.7, 45.4, "AMERICAS", False),
    (19, 77.2, 28.6, "ASIA", False),
    (20, 24.1, 56.9, "EUROPE", False),
    (21, 125.8, 39.0, "ASIA", False),
    (22, 5.4, 43.3, "EUROPE", False),
]


def proj(lon, lat):
    x = MX0 + (lon - LON0) / (LON1 - LON0) * (MX1 - MX0)
    y = MY0 + (LAT0 - lat) / (LAT0 - LAT1) * (MY1 - MY0)
    return x, y


def draw_map(cv):
    cv.rect(MX0, MY0, MX1, MY1, WATER)
    for lon in (-120, -60, 0, 60, 120):
        x, _ = proj(lon, 0)
        cv.rect(x, MY0, x + 1, MY1, GRID)
    for lat in (60, 30, 0, -30):
        _, y = proj(0, lat)
        cv.rect(MX0, y, MX1, y + 1, GRID)
    for poly in LAND:
        cv.polygon([proj(lon, lat) for lon, lat in poly], SAND)

    # Place markers, nudging them apart; leader lines keep the true position.
    placed = []
    for sid, lon, lat, region, _ in STORIES:
        tx, ty = proj(lon, lat)
        best = None
        for rad in (0, 11, 15, 20, 26, 32):
            for ang in (90, 270, 0, 180, 45, 135, 225, 315):
                if rad == 0:
                    cand = (tx, ty)
                else:
                    a = math.radians(ang)
                    cand = (tx + rad * math.cos(a), ty - rad * math.sin(a))
                if not (MX0 + 9 <= cand[0] <= MX1 - 9
                        and MY0 + 9 <= cand[1] <= MY1 - 9):
                    continue
                if all(math.hypot(cand[0] - p[0], cand[1] - p[1]) >= 13.0
                       for p in placed):
                    best = cand
                    break
            if best:
                break
        if best is None:
            best = (tx, ty)
        if math.hypot(best[0] - tx, best[1] - ty) > 2:
            cv.line(tx, ty, best[0], best[1], (120, 120, 120), 1)
            cv.circle(tx, ty, 1.2, (90, 90, 90))
        col = REGION[region]
        cv.circle(best[0], best[1], 6, col)
        label = str(sid)
        cv.mini(int(best[0] - (len(label) * 4 - 1) / 2), int(best[1] - 2.5),
                label, PAPER)
        placed.append(best)


# ---------------------------------------------------------------------------
# Drawn scenes for the card bands (238 x 44 each).
# ---------------------------------------------------------------------------
def burst(cv, cx, cy, r, c):
    for k in range(8):
        a = k * math.pi / 4
        cv.line(cx + math.cos(a) * r * 0.4, cy + math.sin(a) * r * 0.4,
                cx + math.cos(a) * r, cy + math.sin(a) * r, c, 2)


def scene_kuwait(cv, x, y, w, h):
    cv.rect(x, y, x + w, y + h, (240, 228, 206))
    cv.rect(x, y + h - 9, x + w, y + h, (224, 208, 182))
    for dx, dw, dh in ((14, 22, 16), (42, 16, 24), (66, 26, 13),
                       (104, 18, 20), (132, 24, 11), (168, 20, 15)):
        cv.rect(x + dx, y + h - 9 - dh, x + dx + dw, y + h - 9, (210, 198, 178))
    # quadcopter drone
    dx0, dy0 = x + 34, y + 15
    cv.rect(dx0 - 6, dy0 - 2, dx0 + 6, dy0 + 2, INK)
    for ox in (-7, 7):
        cv.circle(dx0 + ox, dy0 - 4, 3, INK)
    cv.dashed(dx0 + 10, dy0 + 3, x + 132, y + 24, RED, 1, 4, 4)
    burst(cv, x + 140, y + 25, 9, RED)
    cv.circle(x + 140, y + 25, 3, (240, 160, 60))


def scene_hormuz(cv, x, y, w, h):
    cv.rect(x, y, x + w, y + h, (196, 216, 228))
    cv.rect(x, y, x + w, y + 6, SAND)
    cv.rect(x, y + h - 6, x + w, y + h, SAND)
    for tx, s in ((38, 1.0), (118, 0.7)):
        ty = y + h - 14
        L = int(56 * s)
        cv.polygon([(x + tx, ty), (x + tx + L, ty), (x + tx + L, ty + 5),
                    (x + tx + L - 6, ty + 8), (x + tx + 6, ty + 8),
                    (x + tx, ty + 5)], INK)
        cv.rect(x + tx + L - 16, ty - 9 * s, x + tx + L - 6, ty, INK)
        cv.rect(x + tx + L - 13, ty - 13 * s, x + tx + L - 9, ty - 9 * s, INK)
    cv.circle(x + 76, y + h - 30, 4, GREY)
    cv.circle(x + 70, y + h - 36, 5, (178, 186, 194))
    cv.dashed(x + 200, y + 6, x + 200, y + h - 6, RED, 2, 5, 4)
    cv.line(x + 192, y + 14, x + 208, y + 30, RED, 3)
    cv.line(x + 192, y + 30, x + 208, y + 14, RED, 3)


def scene_brussels(cv, x, y, w, h):
    cv.rect(x, y, x + w, y + h, (220, 230, 240))
    base = y + h - 6
    cv.rect(x + 26, base - 13, x + 168, base, (240, 242, 246))
    cv.polygon([(x + 20, base - 13), (x + 96, base - 28), (x + 174, base - 13)],
               (248, 248, 250))
    cv.line(x + 20, base - 13, x + 96, base - 28, INK, 2)
    cv.line(x + 174, base - 13, x + 96, base - 28, INK, 2)
    cv.rect(x + 26, base - 13, x + 168, base - 11, INK)
    for k in range(6):
        cx = x + 38 + k * 21
        cv.rect(cx, base - 11, cx + 5, base, INK)
    cv.line(x + 96, base - 26, x + 104, base - 16, RED, 2)
    cv.line(x + 104, base - 16, x + 94, base - 5, RED, 2)
    for k in range(8):
        a = -math.pi / 2 + k * math.pi / 4
        cv.circle(x + 204 + 9 * math.cos(a), y + 12 + 9 * math.sin(a), 1.6,
                  (40, 60, 140))


def scene_kyiv(cv, x, y, w, h):
    cv.rect(x, y, x + w, y + h, (24, 40, 68))
    for dx, dw, dh in ((8, 14, 14), (28, 18, 22), (52, 12, 10), (72, 20, 18),
                       (100, 14, 12), (122, 20, 20), (150, 12, 14),
                       (172, 18, 16), (198, 14, 12), (220, 12, 18)):
        cv.rect(x + dx, y + h - dh, x + dx + dw, y + h, (36, 54, 84))
    for dx in (32, 38, 78, 84, 128, 134, 178, 184):
        cv.rect(x + dx, y + 28, x + dx + 2, y + 30, (198, 206, 120))
    cv.polygon([(x + 60, y + 4), (x + 72, y + 4), (x + 64, y + 18),
                (x + 74, y + 18), (x + 56, y + 40), (x + 62, y + 24),
                (x + 52, y + 24)], (240, 196, 72))


def scene_tallinn(cv, x, y, w, h):
    cv.rect(x, y, x + w, y + h, (204, 220, 204))
    base = y + h - 6
    for tx, s in ((22, 1.0), (48, 0.75), (150, 0.9), (178, 0.7), (204, 0.85)):
        cx = x + tx
        cv.rect(cx - 2, base - 8 * s, cx + 2, base - 2, (96, 88, 70))
        cv.polygon([(cx - 10 * s, base - 8 * s), (cx + 10 * s, base - 8 * s),
                    (cx, base - 28 * s)], (66, 104, 74))
    cv.rect(x, base - 8, x + w, base, (120, 118, 116))
    for dx in range(10, w - 16, 28):
        cv.rect(x + dx, base - 7, x + dx + 10, base - 5, PAPER)
    cv.rect(x + 104, base - 26, x + 108, base - 8, INK)
    cv.rect(x + 92, base - 26, x + 120, base - 22, RED)
    cv.rect(x + 94, base - 26, x + 98, base - 22, PAPER)
    cv.rect(x + 104, base - 26, x + 108, base - 22, PAPER)


def scene_egypt(cv, x, y, w, h):
    cv.rect(x, y, x + w, y + h, (240, 224, 192))
    cv.circle(x + w - 32, y + 13, 10, (232, 168, 72))
    cv.rect(x + 6, y + h - 18, x + w - 6, y + h - 8, (96, 94, 96))
    for dx in range(14, w - 20, 26):
        cv.rect(x + dx, y + h - 13, x + dx + 10, y + h - 11, (238, 232, 210))
    cv.dashed(x + 16, y + h - 8, x + 96, y + h - 20, RED, 2, 5, 4)
    cv.line(x + 104, y + h - 26, x + 116, y + h - 14, RED, 2)
    cv.line(x + 104, y + h - 14, x + 116, y + h - 26, RED, 2)


def scene_miami(cv, x, y, w, h):
    cv.rect(x, y, x + w, y + h, (206, 222, 234))
    cv.rect(x, y + h - 14, x + w, y + h, (108, 114, 122))
    for dx in range(10, w - 8, 24):
        cv.rect(x + dx, y + h - 8, x + dx + 9, y + h - 6, (238, 236, 230))
    bx, by = x + 74, y + h - 21
    cv.rect(bx, by, bx + 58, by + 6, (246, 244, 240))
    cv.polygon([(bx + 46, by), (bx + 56, by - 12), (bx + 61, by - 12),
                (bx + 58, by + 6)], (246, 244, 240))
    cv.polygon([(bx + 10, by + 6), (bx + 24, by + 13), (bx + 32, by + 13),
                (bx + 22, by + 6)], (236, 234, 228))
    cv.rect(bx + 28, by - 3, bx + 44, by, (60, 70, 90))
    cv.circle(bx + 8, by + 7, 2, INK)
    cv.circle(bx + 50, by + 7, 2, INK)
    cv.line(x + w - 30, y + 8, x + w - 18, y + 20, RED, 3)
    cv.line(x + w - 30, y + 20, x + w - 18, y + 8, RED, 3)


# ---------------------------------------------------------------------------
# Page furniture
# ---------------------------------------------------------------------------
def draw_header(cv):
    cv.rect(0, 0, W, 22, NAVY)
    cv.text(16, 8, "THE WORLD IN ONE DAY", PAPER, 1)
    right = "22 STORIES \u00b7 6 REGIONS \u00b7 NEWS OF 27 NOVEMBER 2026"
    cv.text(W - 16 - (len(right) * 6 - 1), 8, right, (198, 208, 224), 1)

    cv.text2_center(W // 2, 26, "FRIDAY 27 NOVEMBER 2026", NAVY, 6, 8)
    cv.rect(16, 88, W - 16, 89, RULE)
    cv.rect(16, 91, W - 16, 92, RULE)
    cv.text_center(W // 2, 97, "DRONES AND TANKERS RAISE THE STAKES AROUND KUWAIT AND HORMUZ -",
                   RED, 2)
    cv.text_center(W // 2, 113, "EU SUMMIT STALLS ON A UKRAINE LOAN AS STORMS SNARL US TRAVEL",
                   RED, 2)

    chips = (("EUROPE 8", "EUROPE"), ("MIDDLE EAST 5", "MIDDLE EAST"),
             ("ASIA 4", "ASIA"), ("AMERICAS 3", "AMERICAS"),
             ("AFRICA 1", "AFRICA"), ("WORLD 1", "WORLD"))
    widths = [len(t) * 6 + 14 for t, _ in chips]
    x = (W - (sum(widths) + 8 * (len(widths) - 1))) // 2
    for (label, key), w in zip(chips, widths):
        cv.rect(x, 136, x + w, 154, REGION[key])
        cv.text(x + 7, 141, label, PAPER, 1)
        x += w + 8


def draw_map_panel(cv):
    cv.rect(17, 158, W - 17, 159, RULE)
    cv.rect(17, 451, W - 17, 452, RULE)
    cv.rect(17, 158, 18, 452, RULE)
    cv.rect(W - 18, 158, W - 17, 452, RULE)
    cv.text(25, 166, "WHERE IT HAPPENED - NUMBERS MATCH THE STORIES BELOW",
            INK, 1)
    draw_map(cv)
    cv.text(25, 442, "MARKER COLOUR = REGION: BLUE EUROPE, RED MIDDLE EAST, "
            "BROWN ASIA, PURPLE AMERICAS, GREEN AFRICA, GREY WORLD. "
            "THE MAP IS SIMPLIFIED.", MUTED, 1)


def news_card(cv, x, y, w, h, scene, place, region, status, headline, body,
              source):
    cv.rect(x, y, x + w, y + h, PAPER)
    cv.rect(x, y, x + w, y + 1, RULE)
    cv.rect(x, y + h - 1, x + w, y + h, RULE)
    cv.rect(x, y, x + 1, y + h, RULE)
    cv.rect(x + w - 1, y, x + w, y + h, RULE)
    scene(cv, x + 1, y + 1, w - 2, 44)

    pill(cv, x + 6, y + 6, place, NAVY, PAPER, 1)
    col = {"REPORTED": GREEN, "CLAIM": AMBER, "ONGOING": BLUE}[status.split()[0]]
    sw = len(status) * 6 + 12
    pill(cv, x + w - 6 - sw, y + 44 - 6 - 15, status, col, PAPER, 1)

    cv.text(x + 10, y + 50, region, MUTED, 1)
    ty = y + 62
    for line in cv.wrap(headline, 18, 3):
        cv.text(x + 10, ty, line, INK, 2)
        ty += 18
    ty += 5
    for line in cv.wrap(body, 36, 3):
        cv.text(x + 10, ty, line, (58, 64, 76), 1)
        ty += 11
    cv.text(x + 10, y + h - 14, source, MUTED, 1)


CARDS = [
    (scene_kuwait, "KUWAIT", "MIDDLE EAST - IRAN", "REPORTED",
     "TWO ITALIANS KILLED IN KUWAIT DRONE ATTACK",
     "ANSA reports the deaths. Iran denies involvement and offers a joint probe.",
     "ANSA - ANADOLU"),
    (scene_hormuz, "STRAIT OF HORMUZ", "MIDDLE EAST - IRAN", "CLAIM - UNCONFIRMED",
     "GUARDS: TWO TANKERS EXPLODE NEAR HORMUZ",
     "The IRGC says the ships used a US-backed corridor. Not independently verified.",
     "IRGC - US CENTCOM"),
    (scene_brussels, "BRUSSELS", "EUROPE - UKRAINE", "REPORTED",
     "EU BUDGET SUMMIT ENDS IN DISARRAY",
     "Ukraine could receive about 50bn USD next year, but leaders hold red lines.",
     "EURONEWS - WORLD RADIO"),
    (scene_kyiv, "KYIV", "EUROPE - UKRAINE", "REPORTED",
     "ZELENSKYY: EXPECT A BIG GRID STRIKE",
     "Ukrainian intelligence expects a large Russian attack and urges the US to press Putin.",
     "AP - WORLD RADIO"),
    (scene_tallinn, "TALLINN", "EUROPE - BALTICS", "ONGOING",
     "ESTONIA SHUTS ALL RUSSIAN CROSSINGS",
     "Latvia and Estonia also issued drone warnings amid reported attacks in Russia.",
     "EURONEWS - ANADOLU"),
    (scene_egypt, "EGYPT", "AFRICA - ACCIDENT", "REPORTED",
     "31 DEAD IN EGYPT HIGHWAY CRASH",
     "The crash on an Egyptian highway was among the deadliest of the day.",
     "WORLD RADIO"),
    (scene_miami, "MIAMI", "AMERICAS - AVIATION", "REPORTED",
     "FEDEX JET RUNS OFF MIAMI RUNWAY",
     "The jet from Memphis ran off the end of the runway Wednesday night.",
     "WORLD RADIO"),
]

NUMBERS = (("2", "ITALIANS KILLED IN KUWAIT ATTACK"),
           ("50", "HOUTHI TARGETS HIT PER COALITION"),
           ("5", "ESTONIA SHUTS RUSSIA CROSSINGS"),
           ("31", "DEAD IN EGYPT HIGHWAY CRASH"))


def draw_cards(cv):
    xs = (17, 267, 517, 767)
    for i, card in enumerate(CARDS):
        cx = xs[i % 4]
        cy = 460 if i < 4 else 650
        news_card(cv, cx, cy, 240, 182, *card)

    x, y, w, h = xs[3], 650, 240, 182
    cv.rect(x, y, x + w, y + h, NAVY)
    cv.text(x + 14, y + 12, "THE DAY IN NUMBERS", PAPER, 2)
    for i, (num, label) in enumerate(NUMBERS):
        ny = y + 40 + i * 34
        cv.text(x + 14, ny, num, (240, 196, 120), 3)
        for k, line in enumerate(cv.wrap(label, 27, 2)):
            cv.text(x + 64, ny + 4 + k * 11, line, (198, 208, 224), 1)


BRIEFS = (
    ("8", "BELGRADE: STUDENTS PICK A CHEMIST PROFESSOR"),
    ("9", "PARIS: AFP HIT BY CYBERATTACK, PLATFORMS OFFLINE"),
    ("10", "US COASTS: THANKSGIVING STORMS FLOOD ROADS"),
    ("11", "YEMEN: COALITION SAYS 50 HOUTHI TARGETS HIT"),
    ("12", "ISLAMABAD: PAKISTAN HOSTS SAUDI-TURKIYE TALKS"),
    ("13", "ANKARA: TURKIYE REJECTS EU RESOLUTION ON LIBYA"),
    ("14", "BAGHDAD: TRUMP BACKS MORE STATE AUTHORITY"),
    ("15", "UN: FUNDING CUTS CLOSE REFUGEE SHELTERS"),
    ("16", "BANGKOK: THAILAND EYES MYANMAR MINE RUNOFF"),
    ("17", "CRIMEA: FOUR JEHOVAH'S WITNESSES CONVICTED"),
    ("18", "OTTAWA: PETITION SEEKS US ENVOY'S EXPULSION"),
    ("19", "SOUTH ASIA: MILLIONS OF WIVES UNPROTECTED"),
    ("20", "RIGA: DRONE WARNINGS AMID REPORTED ATTACKS"),
    ("21", "PYONGYANG: KIM WATCHES RUSSIAN PERFORMERS"),
    ("22", "MARSEILLE: LEVESKI FILM SCREENS NAZI SALUTE"),
)


def draw_briefs(cv):
    cv.text(17, 840, "ALSO ON FRIDAY 27 NOVEMBER", INK, 2)
    cv.rect(17, 858, W - 17, 859, RULE)
    for i, (num, text) in enumerate(BRIEFS):
        col = i // 5
        row = i % 5
        x = 17 + col * 337
        y = 866 + row * 13
        cv.text(x, y, num, RED, 1)
        cv.text(x + 20, y, text, INK, 1)


def draw_note(cv):
    cv.rect(17, 936, W - 17, 937, RULE)
    cv.text(17, 943, "HOW SURE: REPORTED = CARRIED BY WIRES, OUTLETS OR "
            "OFFICIALS. CLAIM = ONE SIDE'S ACCOUNT, LABELLED AS SUCH. "
            "ONGOING = STILL UNFOLDING.", (58, 64, 76), 1)
    cv.text(17, 956, "SCENES ARE DRAWN ILLUSTRATIONS, NOT PHOTOGRAPHS. "
            "THE MAP IS SIMPLIFIED AND MARKER POSITIONS ARE APPROXIMATE.",
            (58, 64, 76), 1)
    cv.text(17, 969, "DATE NOTE: COMPILED FROM BRIEFINGS DATED 27 NOVEMBER "
            "2026. SOME EVENTS BEGAN THE DAY BEFORE, SUCH AS THE MIAMI "
            "RUNWAY OVERSHOOT.", MUTED, 1)


def draw_footer(cv):
    cv.rect(0, 990, W, 1024, NAVY)
    cv.text(16, 1004, "SOURCES: ANADOLU, EURONEWS, AP, REUTERS, WORLD RADIO, "
            "MORNING STAR", (198, 208, 224), 1)
    note = "COMPILED BY AN AI AGENT FOR MAKEFUN - 27 NOVEMBER 2026"
    cv.text(W - 16 - (len(note) * 6 - 1), 1004, note, PAPER, 1)


def build():
    cv = Canvas(W, H, CREAM)
    draw_header(cv)
    draw_map_panel(cv)
    draw_cards(cv)
    draw_briefs(cv)
    draw_note(cv)
    draw_footer(cv)
    return png_bytes(W, H, cv.px)


if __name__ == "__main__":
    written = write_output(build())
    print("wrote", written)


