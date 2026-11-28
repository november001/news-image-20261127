#!/usr/bin/env python3
"""Sum up 27 November 2026 world news in one 1024x1024 PNG.

Standard library only. No network, no randomness, no timestamps: every run
produces identical bytes. All news content is static data in this file.

Layout: a news dashboard. One lead card (the Strait of Hormuz), six story
cards with category tags (Ukraine, New Zealand, the Gulf, the EU budget,
markets, tech) and a bottom ticker of three more stories.
"""
import math
import os
import struct
import zlib

W = 1024
H = 1024

# Palette
NAVY = (13, 27, 48)
WHITE = (255, 255, 255)
INK = (26, 30, 38)
INK_2 = (74, 84, 100)
MUTED = (166, 180, 200)
BG = (242, 245, 249)
BORDER = (212, 219, 230)
SHADOW = (226, 231, 238)
WATER = (34, 82, 130)
LAND = (226, 212, 176)
LAND_EDGE = (152, 128, 88)
SMOKE = (92, 96, 104)
HULL = (42, 48, 58)
RED = (200, 42, 42)
FLAME = (255, 152, 32)
CYAN = (36, 214, 232)
YELLOW = (246, 200, 44)
BLUE = (54, 112, 200)
ORANGE = (228, 122, 46)
VIOLET = (128, 92, 200)
TEAL = (26, 150, 142)
SLATE = (96, 100, 112)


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
        x0, y0 = max(0, int(x0)), max(0, int(y0))
        x1, y1 = min(self.w, int(x1)), min(self.h, int(y1))
        if x0 >= x1 or y0 >= y1:
            return
        row = bytes(c) * (x1 - x0)
        for y in range(y0, y1):
            i = (y * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def round_rect(self, x0, y0, x1, y1, r, c):
        for y in range(int(y0), int(y1)):
            dy = 0.0
            if y < y0 + r:
                dy = (y0 + r) - (y + 0.5)
            elif y >= y1 - r:
                dy = (y + 0.5) - (y1 - r)
            inset = 0.0
            if dy > 0:
                inset = r - math.sqrt(max(0.0, r * r - dy * dy))
            self.rect(x0 + inset, y, x1 - inset, y + 1, c)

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

    def line(self, x0, y0, x1, y1, c, t=3):
        steps = max(1, int(max(abs(x1 - x0), abs(y1 - y0)) * 2))
        for i in range(steps + 1):
            u = i / steps
            self.circle(x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, t / 2.0, c)

    def dashed(self, x0, y0, x1, y1, c, t=4, dash=12, gap=8):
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


# ---------------------------------------------------------------------------
# Card chrome
# ---------------------------------------------------------------------------
def card(cv, x0, y0, x1, y1, accent):
    cv.round_rect(x0 + 1, y0 + 3, x1 + 2, y1 + 4, 14, SHADOW)
    cv.round_rect(x0, y0, x1, y1, 14, BORDER)
    cv.round_rect(x0 + 2, y0 + 2, x1 - 2, y1 - 2, 12, WHITE)
    cv.round_rect(x0 + 12, y0 + 2, x1 - 12, y0 + 9, 4, accent)


def chip(cv, x, y, label, color):
    w = len(label) * 12 + 12
    cv.round_rect(x, y, x + w, y + 22, 11, color)
    cv.text(x + 6, y + 4, label, WHITE, 2)
    return w


def story_card(cv, x0, y0, x1, y1, accent, tag, title, lines,
               chip_at="tr", icon=None):
    card(cv, x0, y0, x1, y1, accent)
    cw = len(tag) * 12 + 12
    if chip_at == "tr":
        chip(cv, x1 - 16 - cw, y0 + 12, tag, accent)
    else:
        chip(cv, x1 - 16 - cw, y1 - 34, tag, accent)
    cv.text(x0 + 16, y0 + 12, title, INK, 2)
    for i, line in enumerate(lines):
        cv.text(x0 + 16, y0 + 46 + i * 24, line, INK_2, 2)
    if icon is not None:
        icon(cv, x1 - 72, y1 - 72, 56, 56)


# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
def draw_header(cv):
    cv.rect(0, 0, W, 120, NAVY)
    cv.rect(0, 116, W, 120, YELLOW)
    cv.text_center(W // 2, 10, "THE WORLD IN ONE IMAGE", MUTED, 2)
    cv.text_center(W // 2, 32, "27 NOVEMBER 2026", WHITE, 4)
    cv.text_center(W // 2, 84, "GULF WAR - EU BUDGET - NZ DEADLOCK - OIL - TECH",
                   (204, 218, 238), 2)


# ---------------------------------------------------------------------------
# Lead card: Strait of Hormuz
# ---------------------------------------------------------------------------
def draw_lead(cv):
    x0, y0, x1, y1 = 16, 128, 608, 548
    card(cv, x0, y0, x1, y1, RED)
    cw = 3 * 12 + 12
    chip(cv, x1 - 16 - cw, y0 + 12, "WAR", RED)
    cv.text(x0 + 18, y0 + 14, "STRAIT OF HORMUZ SHUT", INK, 3)

    mx0, my0, mx1, my1 = x0 + 16, y0 + 62, x1 - 16, y0 + 334
    cv.rect(mx0, my0, mx1, my1, WATER)

    iran = [(mx0, my0), (mx1, my0), (mx1, 292), (520, 282), (450, 268),
            (380, 254), (310, 238), (240, 228), (170, 224), (100, 230),
            (mx0, 240)]
    cv.polygon(iran, LAND)
    for k in range(len(iran)):
        a, b = iran[k], iran[(k + 1) % len(iran)]
        cv.line(a[0], a[1], b[0], b[1], LAND_EDGE, 2)

    oman = [(mx0, my1), (mx0, 386), (110, 390), (190, 394), (260, 398),
            (320, 394), (360, 374), (392, 366), (430, 376), (480, 386),
            (530, 392), (mx1, 396), (mx1, my1)]
    cv.polygon(oman, LAND)
    for k in range(len(oman)):
        a, b = oman[k], oman[(k + 1) % len(oman)]
        cv.line(a[0], a[1], b[0], b[1], LAND_EDGE, 2)

    cv.text(mx0 + 20, my0 + 16, "IRAN", (108, 82, 40), 2)
    cv.text(mx0 + 18, 316, "GULF", (152, 196, 232), 2)
    cv.text(420, 330, "HORMUZ", (168, 208, 240), 2)
    cv.text(mx1 - 96, 372, "OMAN", WHITE, 2)
    cv.line(mx1 - 74, 386, mx1 - 74, 396, WHITE, 2)

    cv.dashed(392, 276, 388, 372, RED, 4, 10, 7)
    cv.line(372, 306, 404, 338, RED, 5)
    cv.line(372, 338, 404, 306, RED, 5)

    cv.polygon([(150, 348), (292, 348), (292, 330), (276, 323),
                (168, 323), (150, 334)], HULL)
    cv.rect(168, 338, 288, 343, (72, 80, 94))
    cv.rect(252, 302, 288, 330, HULL)
    cv.rect(258, 309, 280, 317, (120, 180, 210))
    cv.rect(260, 286, 272, 302, HULL)
    cv.rect(260, 292, 272, 297, RED)
    cv.line(176, 323, 176, 308, HULL, 2)
    cv.circle(268, 276, 5, SMOKE)
    cv.circle(258, 265, 6, SMOKE)
    cv.circle(269, 255, 4, SMOKE)
    cv.star(172, 352, 24, 10, 8, RED)
    cv.star(172, 352, 13, 6, 8, FLAME)

    cv.text(x0 + 18, y0 + 350, "IRAN VOWS CLOSURE, US BLOCKADE HOLDS", INK, 2)
    cv.text(x0 + 18, y0 + 374, "TANKER HIT BY A MINE IN THE GULF OF OMAN",
            INK_2, 2)


# ---------------------------------------------------------------------------
# Icons (drawn inside a box at the card's bottom right)
# ---------------------------------------------------------------------------
def icon_refinery(cv, x, y, w, h):
    base = y + h - 6
    cv.rect(x + 2, base - 26, x + 16, base, (68, 74, 86))
    cv.rect(x + 22, base - 18, x + 36, base, (68, 74, 86))
    cv.rect(x + 42, base - 30, x + 56, base, (68, 74, 86))
    cv.rect(x, base - 4, x + 56, base, (68, 74, 86))
    cv.polygon([(x + 45, base - 30), (x + 53, base - 30), (x + 49, base - 46)],
               FLAME)
    cv.circle(x + 49, base - 52, 5, SMOKE)
    cv.circle(x + 42, base - 60, 6, SMOKE)


def icon_eu(cv, x, y, w, h):
    cx, cy = x + w / 2.0, y + h / 2.0
    for k in range(10):
        ang = -math.pi / 2 + k * 2 * math.pi / 10
        cv.circle(cx + 22 * math.cos(ang), cy + 22 * math.sin(ang), 4, VIOLET)
    cv.line(cx - 4, cy - 30, cx + 6, cy + 30, WHITE, 5)
    cv.line(cx - 4, cy - 30, cx + 6, cy + 30, (160, 130, 216), 2)


def icon_market(cv, x, y, w, h):
    pts = [(x + 2, y + h - 12), (x + 12, y + h - 24), (x + 22, y + h - 18),
           (x + 34, y + h - 38), (x + 44, y + h - 30), (x + 56, y + h - 50)]
    for a, b in zip(pts[:-1], pts[1:]):
        cv.line(a[0], a[1], b[0], b[1], TEAL, 3)
    cv.circle(pts[-1][0], pts[-1][1], 4, TEAL)


def icon_screen(cv, x, y, w, h):
    cv.round_rect(x + 2, y + 8, x + 54, y + 46, 4, (70, 74, 86))
    cv.round_rect(x + 5, y + 11, x + 51, y + 43, 3, (204, 210, 222))
    cv.line(x + 14, y + 14, x + 42, y + 40, INK, 3)
    cv.line(x + 24, y + 12, x + 36, y + 26, INK, 2)
    cv.rect(x + 20, y + 50, x + 36, y + 56, (70, 74, 86))


# ---------------------------------------------------------------------------
# Story cards
# ---------------------------------------------------------------------------
def draw_ukraine(cv):
    x0, y0, x1, y1 = 624, 128, 1008, 334
    card(cv, x0, y0, x1, y1, RED)
    cw = 3 * 12 + 12
    chip(cv, x1 - 16 - cw, y1 - 34, "WAR", RED)
    cv.text(x0 + 16, y0 + 14, "UKRAINE: LASER VS DRONES", INK, 2)

    cv.rect(x0 + 16, y0 + 104, x1 - 176, y0 + 107, (184, 192, 204))
    for x in (x0 + 46, x0 + 96, x0 + 146):
        cv.line(x - 16, y0 + 104, x, y0 + 44, INK, 2)
        cv.line(x + 16, y0 + 104, x, y0 + 44, INK, 2)
        cv.line(x - 10, y0 + 74, x + 10, y0 + 74, INK, 2)
    cv.line(x0 + 46, y0 + 46, x0 + 96, y0 + 46, INK, 2)

    cv.line(x0 + 130, y0 + 92, x1 - 72, y0 + 42, CYAN, 7)
    cv.line(x0 + 130, y0 + 92, x1 - 72, y0 + 42, WHITE, 2)
    cv.star(x1 - 64, y0 + 38, 18, 7, 8, FLAME)
    cv.star(x1 - 64, y0 + 38, 10, 4, 8, WHITE)

    cv.text(x0 + 16, y0 + 124, "KYIV TESTS A LASER", INK, 2)
    cv.text(x0 + 16, y0 + 146, "NK HALTS ARMS TO RUSSIA", INK_2, 2)


def draw_nz(cv):
    x0, y0, x1, y1 = 624, 346, 1008, 548
    card(cv, x0, y0, x1, y1, BLUE)
    cw = 8 * 12 + 12
    chip(cv, x1 - 16 - cw, y0 + 12, "POLITICS", BLUE)
    cv.text(x0 + 16, y0 + 12, "NZ: NO MAJORITY", INK, 2)

    bx0, bx1 = x0 + 16, x1 - 16
    by0, by1 = y0 + 60, y0 + 90
    total = bx1 - bx0
    left_w = total * 58 // 130
    mid_w = total * 7 // 130
    cv.rect(bx0, by0, bx0 + left_w, by1, BLUE)
    cv.rect(bx0 + left_w, by0, bx0 + left_w + mid_w, by1, YELLOW)
    cv.rect(bx0 + left_w + mid_w, by0, bx1, by1, ORANGE)

    mk = bx0 + total * 66 // 130
    cv.rect(mk - 1, by0 - 8, mk + 1, by1 + 8, INK)
    cv.text(mk - 8, by1 + 10, "66", INK, 1)

    cv.text(bx0, y0 + 118, "58 LEFT  7 MID  65 RIGHT", INK, 2)
    cv.text(bx0, y0 + 142, "66 SEATS NEEDED TO GOVERN", INK_2, 2)


def draw_gulf(cv):
    story_card(cv, 16, 560, 500, 714, ORANGE, "GULF", "SAUDI REFINERY HIT", (
        "JAZAN BLAST KILLS ONE WORKER",
        "KUWAIT DRONE KILLS 2 ITALIANS",
        "COALITION STRIKES 50 SITES",
        "HOUTHI MEDIA: 11 DEAD IN TAIZ",
    ), icon=icon_refinery)


def draw_eu(cv):
    story_card(cv, 516, 560, 1008, 714, VIOLET, "EUROPE", "EU BUDGET SUMMIT FAILS", (
        "LEADERS QUIT WITH NO DEAL",
        "TALKS RESUME IN DECEMBER",
        "MELONI: DEAL LIGHT YEARS AWAY",
        "1.78 TRILLION EUR AT STAKE",
    ), icon=icon_eu)


def draw_markets(cv):
    story_card(cv, 16, 726, 500, 880, TEAL, "MARKETS", "OIL AT A MONTH HIGH", (
        "BRENT NEAR 95 USD, SUPPLY FEARS",
        "WALL STREET UP ON BLACK FRIDAY",
        "FIRST WEEKLY GAIN THIS MONTH",
        "OPEC MEETS ON SUNDAY",
    ), icon=icon_market)


def draw_tech(cv):
    story_card(cv, 516, 726, 1008, 880, SLATE, "TECH", "AFP HIT BY CYBERATTACK", (
        "AFP TAKES ITS PLATFORM OFFLINE",
        "GLOBAL NEWS WIRE DISRUPTED",
        "CONTENT SYSTEM OFFLINE",
        "CAUSE NOT YET DISCLOSED",
    ), icon=icon_screen)


# ---------------------------------------------------------------------------
# Ticker
# ---------------------------------------------------------------------------
def draw_ticker(cv):
    cv.rect(0, 888, W, 1024, NAVY)
    cv.rect(0, 888, W, 892, YELLOW)
    cv.circle(34, 912, 4, RED)
    cv.text(46, 906, "ALSO ON 27 NOVEMBER", MUTED, 2)
    items = (
        "TRUMP: VICTORY IN IRAN IS AT HAND",
        "JAMAICA BOOK A 2027 WORLD CUP PLACE",
        "OIL WASHES ASHORE ON UAE BEACHES",
    )
    for k, item in enumerate(items):
        y = 936 + k * 28
        cv.rect(34, y + 4, 44, y + 12, YELLOW)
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
    cv = Canvas(W, H, BG)
    draw_header(cv)
    draw_lead(cv)
    draw_ukraine(cv)
    draw_nz(cv)
    draw_gulf(cv)
    draw_eu(cv)
    draw_markets(cv)
    draw_tech(cv)
    draw_ticker(cv)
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