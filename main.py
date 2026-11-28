#!/usr/bin/env python3
"""Sum up 27 November 2026 world news in one 1024x1024 PNG.

Standard library only. No network, no randomness, no timestamps: every run
produces identical bytes. All news content is static data in this file.

Stories drawn (all reported on Friday 27 November 2026):
  1. The Strait of Hormuz stays shut and the US naval blockade of Iranian
     ports holds; a Saudi refinery is hit and the Saudi-led coalition strikes
     50 Houthi targets across Yemen.
  2. Ukraine tests a laser weapon against drones while North Korea halts arms
     shipments to Russia; Russia prepares a new strike on the power grid.
  3. New Zealand's official election count leaves a hung parliament: 65 seats
     for the right bloc, 58 for the left, 7 centrist seats deciding, 66 needed
     to govern.
  Footer: a Kuwait drone attack kills two Italians, the EU budget summit ends
  in disarray, and Agence France-Presse is hit by a cyberattack.
"""
import math
import os
import struct
import zlib

W = 1024
H = 1024

# Palette
NAVY = (14, 30, 54)
WHITE = (255, 255, 255)
INK = (28, 30, 34)
MUTED = (176, 190, 210)
PANEL_BG = (240, 243, 247)
PANEL_EDGE = (196, 204, 214)
WATER = (36, 84, 132)
WATER_2 = (52, 106, 156)
LAND = (224, 209, 170)
LAND_EDGE = (150, 126, 84)
SMOKE = (86, 90, 98)
HULL = (44, 50, 60)
RED = (198, 40, 40)
FLAME = (255, 150, 30)
CYAN = (40, 220, 235)
LEFT_C = (54, 112, 200)
RIGHT_C = (228, 122, 46)
MID_C = (246, 200, 44)
GROUND = (168, 176, 188)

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
        """Fill [x0, x1) x [y0, y1)."""
        x0, y0 = max(0, x0), max(0, y0)
        x1, y1 = min(self.w, x1), min(self.h, y1)
        if x0 >= x1 or y0 >= y1:
            return
        row = bytes(c) * (x1 - x0)
        for y in range(y0, y1):
            i = (y * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def frame(self, x0, y0, x1, y1, c, t=2):
        self.rect(x0, y0, x1, y0 + t, c)
        self.rect(x0, y1 - t, x1, y1, c)
        self.rect(x0, y0, x0 + t, y1, c)
        self.rect(x1 - t, y0, x1, y1, c)

    def circle(self, cx, cy, r, c):
        for y in range(int(math.floor(cy - r)), int(math.ceil(cy + r)) + 1):
            for x in range(int(math.floor(cx - r)), int(math.ceil(cx + r)) + 1):
                if (x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2 <= r * r:
                    self.put(x, y, c)

    def ring(self, cx, cy, r, c, t=2):
        outer = r + t / 2.0
        inner = r - t / 2.0
        for y in range(int(math.floor(cy - outer)), int(math.ceil(cy + outer)) + 1):
            for x in range(int(math.floor(cx - outer)), int(math.ceil(cx + outer)) + 1):
                d2 = (x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2
                if inner * inner <= d2 <= outer * outer:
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

    def line(self, x0, y0, x1, y1, c, t=3):
        steps = max(1, int(max(abs(x1 - x0), abs(y1 - y0)) * 2))
        for i in range(steps + 1):
            u = i / steps
            self.circle(x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, t / 2.0, c)

    def dashed(self, x0, y0, x1, y1, c, t=4, dash=14, gap=10):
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


# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
def draw_header(cv):
    cv.rect(0, 0, W, 142, NAVY)
    cv.rect(0, 142, W, 146, MID_C)
    cv.text_center(W // 2, 18, "THE WORLD IN ONE IMAGE", MUTED, 2)
    cv.text_center(W // 2, 44, "27 NOVEMBER 2026", WHITE, 5)
    cv.text_center(W // 2, 102, "HORMUZ SHUT - GULF AT WAR - NZ DEADLOCK",
                   (200, 216, 236), 2)


# ---------------------------------------------------------------------------
# Panel 1: the Strait of Hormuz stays shut
# ---------------------------------------------------------------------------
def draw_lead(cv):
    x0, y0, x1, y1 = 16, 160, 1008, 600
    cv.rect(x0, y0, x1, y1, PANEL_BG)
    cv.frame(x0, y0, x1, y1, PANEL_EDGE)
    cv.text(32, 168, "1  STRAIT OF HORMUZ STAYS SHUT", INK, 3)

    map_x0, map_y0, map_x1, map_y1 = 32, 202, 992, 520
    cv.rect(map_x0, map_y0, map_x1, map_y1, WATER)

    # Iran, the northern shore.
    iran = [(map_x0, map_y0), (map_x1, map_y0), (map_x1, 386), (880, 372),
            (760, 352), (640, 330), (520, 306), (400, 288), (280, 276),
            (150, 286), (map_x0, 300)]
    cv.polygon(iran, LAND)
    for k in range(len(iran)):
        a, b = iran[k], iran[(k + 1) % len(iran)]
        cv.line(a[0], a[1], b[0], b[1], LAND_EDGE, 2)

    # Oman and the Musandam peninsula, the southern shore.
    oman = [(map_x0, map_y1), (map_x0, 470), (150, 478), (280, 486),
            (400, 492), (500, 486), (556, 462), (600, 452), (660, 462),
            (760, 474), (880, 482), (map_x1, 486), (map_x1, map_y1)]
    cv.polygon(oman, LAND)
    for k in range(len(oman)):
        a, b = oman[k], oman[(k + 1) % len(oman)]
        cv.line(a[0], a[1], b[0], b[1], LAND_EDGE, 2)

    cv.text(96, 232, "IRAN", (112, 86, 42), 3)
    cv.text(64, 392, "PERSIAN GULF", (156, 200, 234), 2)
    cv.text(676, 400, "GULF OF OMAN", (156, 200, 234), 2)
    cv.text(836, 442, "OMAN", WHITE, 2)
    cv.line(862, 458, 862, 478, WHITE, 2)

    # Closure line across the narrows, with a red cross.
    cv.dashed(596, 336, 588, 456, RED, 5, 12, 8)
    cv.line(568, 382, 612, 424, RED, 6)
    cv.line(568, 424, 612, 382, RED, 6)
    cv.text(624, 424, "CLOSED", (255, 180, 170), 2)

    # A tanker stopped inside the Gulf: low hull, stern house, funnel, smoke.
    cv.polygon([(214, 442), (398, 442), (398, 420), (378, 412),
                (240, 412), (214, 424)], HULL)
    cv.rect(236, 430, 392, 436, (74, 82, 96))
    cv.rect(344, 392, 388, 420, HULL)
    cv.rect(352, 400, 380, 410, (120, 180, 210))
    cv.rect(356, 372, 370, 392, HULL)
    cv.rect(356, 380, 370, 386, RED)
    cv.line(252, 412, 252, 392, HULL, 3)
    cv.circle(366, 358, 7, SMOKE)
    cv.circle(354, 344, 9, SMOKE)
    cv.circle(368, 330, 6, SMOKE)
    for k in range(5):
        cv.dashed(222 + k * 34, 452, 250 + k * 34, 452,
                  (120, 166, 202), 2, 6, 4)

    # Mine strike under the bow.
    cv.star(248, 448, 32, 14, 8, RED)
    cv.star(248, 448, 18, 8, 8, FLAME)
    cv.text(286, 468, "TANKER HIT BY A MINE", WHITE, 2)

    cv.text(32, 530, "IRAN KEEPS HORMUZ SHUT WHILE THE US NAVAL BLOCKADE HOLDS",
            INK, 2)
    cv.text(32, 550, "SAUDI REFINERY HIT, 50 HOUTHI TARGETS STRUCK IN YEMEN",
            INK, 2)
    cv.text(32, 570, "BRENT CRUDE AT A MONTH HIGH AS SUPPLY FEARS RETURN",
            INK, 2)


# ---------------------------------------------------------------------------
# Panel 2: Ukraine
# ---------------------------------------------------------------------------
def draw_ukraine(cv):
    x0, y0, x1, y1 = 16, 612, 500, 880
    cv.rect(x0, y0, x1, y1, PANEL_BG)
    cv.frame(x0, y0, x1, y1, PANEL_EDGE)
    cv.text(28, 622, "2  UKRAINE: LASER VS DRONES", INK, 2)

    cv.rect(28, 836, 488, 840, GROUND)
    pylon_x = [70, 140, 210]
    for x in pylon_x:
        cv.line(x - 20, 836, x, 742, INK, 3)
        cv.line(x + 20, 836, x, 742, INK, 3)
        cv.line(x - 12, 790, x + 12, 790, INK, 2)
        cv.line(x - 16, 812, x + 16, 812, INK, 2)
    for a, b in zip(pylon_x[:-1], pylon_x[1:]):
        cv.line(a, 744, b, 744, INK, 2)

    # Laser beam from the grid to a drone.
    cv.line(168, 806, 414, 726, CYAN, 9)
    cv.line(168, 806, 414, 726, WHITE, 3)
    cv.star(422, 720, 26, 11, 8, FLAME)
    cv.star(422, 720, 14, 6, 8, WHITE)

    cv.text(330, 762, "DRONE DOWN", INK, 2)
    cv.text(28, 686, "RUSSIA PREPARES A GRID STRIKE", INK, 2)
    cv.text(28, 848, "KYIV TESTS A LASER, NK HALTS ARMS", INK, 2)


# ---------------------------------------------------------------------------
# Panel 3: New Zealand
# ---------------------------------------------------------------------------
def seat_layout():
    """130 seats in four rings, each ring split 58 left / 7 centre / 65 right."""
    cx, cy = 762.0, 806.0
    radii = [52, 76, 100, 124]
    counts = [24, 30, 36, 40]
    splits = [(11, 1, 12), (13, 2, 15), (16, 2, 18), (18, 2, 20)]
    assert sum(counts) == 130
    assert sum(s[0] for s in splits) == 58
    assert sum(s[1] for s in splits) == 7
    assert sum(s[2] for s in splits) == 65
    seats = []
    boundary = 0.0
    for r, n, (n_left, n_mid, _n_right) in zip(radii, counts, splits):
        assert n_left + n_mid + _n_right == n
        for k in range(n):
            theta = math.pi - k * math.pi / (n - 1)
            if k < n_left:
                color = LEFT_C
            elif k < n_left + n_mid:
                color = MID_C
            else:
                color = RIGHT_C
            seats.append((theta, r, cx + r * math.cos(theta),
                          cy - r * math.sin(theta), color))
        prev = math.pi - (n_left + n_mid - 1) * math.pi / (n - 1)
        here = math.pi - (n_left + n_mid) * math.pi / (n - 1)
        boundary = (prev + here) / 2.0
    return seats, cx, cy, boundary


def draw_nz(cv):
    x0, y0, x1, y1 = 516, 612, 1008, 880
    cv.rect(x0, y0, x1, y1, PANEL_BG)
    cv.frame(x0, y0, x1, y1, PANEL_EDGE)
    cv.text(528, 622, "3  NEW ZEALAND: NO MAJORITY", INK, 2)

    seats, cx, cy, boundary = seat_layout()
    for _, _, sx, sy, color in seats:
        cv.circle(sx, sy, 8 if color == MID_C else 5, color)

    # Majority marker after seat 65, drawn outside the arc.
    cv.line(cx + 130 * math.cos(boundary), cy - 130 * math.sin(boundary),
            cx + 150 * math.cos(boundary), cy - 150 * math.sin(boundary),
            INK, 5)

    cv.text(528, 832, "65-58, WITH 7 SEATS DECIDING", INK, 2)
    cv.text(528, 852, "130 SEATS, 66 TO GOVERN", INK, 2)


# ---------------------------------------------------------------------------
# Footer ticker
# ---------------------------------------------------------------------------
def draw_footer(cv):
    cv.rect(0, 892, W, 1024, NAVY)
    cv.rect(0, 892, W, 896, MID_C)
    cv.text(32, 904, "ALSO ON 27 NOVEMBER", MUTED, 2)
    items = (
        "KUWAIT: DRONE ATTACK KILLS TWO ITALIANS",
        "EU BUDGET SUMMIT ENDS IN DISARRAY",
        "AFP NEWS AGENCY HIT BY CYBERATTACK",
    )
    for k, item in enumerate(items):
        y = 932 + k * 28
        cv.rect(32, y + 4, 44, y + 12, MID_C)
        cv.text(56, y, item, WHITE, 2)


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
    cv = Canvas(W, H, WHITE)
    draw_header(cv)
    draw_lead(cv)
    draw_ukraine(cv)
    draw_nz(cv)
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