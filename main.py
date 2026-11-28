#!/usr/bin/env python3
"""Sum up 27 November 2026 world news in one 1024x1024 PNG.

Standard library only. No network, no randomness, no timestamps: every run
produces identical bytes. All news content is static data in this file.

Style: a newspaper front page. Masthead, region chips, six story cards with
drawn scenes and REPORTED / CLAIM / ONGOING labels, a numbers panel and a
block of numbered briefs.
"""
import math
import os
import struct
import zlib

W = 1024
H = 1024

CREAM = (247, 244, 237)
PAPER = (255, 253, 249)
INK = (26, 32, 44)
NAVY = (18, 34, 58)
MUTED = (122, 128, 140)
RULE = (198, 190, 176)
RED = (170, 44, 44)
GREEN = (30, 122, 62)
BLUE = (40, 92, 168)
SAND = (226, 210, 178)
WATER = (196, 214, 224)
GREY = (150, 156, 168)
YELLOW = (232, 178, 56)

CHIP = {
    "EUROPE": (28, 64, 140),
    "MIDDLE EAST": (140, 40, 36),
    "ASIA": (150, 90, 40),
    "AMERICAS": (92, 52, 140),
    "AFRICA": (36, 110, 60),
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

    def line(self, x0, y0, x1, y1, c, t=2):
        steps = max(1, int(max(abs(x1 - x0), abs(y1 - y0)) * 2))
        for i in range(steps + 1):
            u = i / steps
            self.circle(x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, t / 2.0, c)

    def dashed(self, x0, y0, x1, y1, c, t=2, dash=7, gap=5):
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

    def text_center(self, cx, y, s, c, scale=1):
        width = len(s) * 6 * scale - scale
        self.text(cx - width // 2, y, s, c, scale)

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


# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
def draw_header(cv):
    cv.rect(0, 0, W, 20, NAVY)
    cv.text(16, 7, "THE WORLD IN ONE DAY", PAPER, 1)
    right = "22 STORIES - 6 REGIONS - NEWS OF 27 NOVEMBER 2026"
    cv.text(W - 16 - (len(right) * 6 - 1), 7, right, (198, 208, 224), 1)

    cv.text_center(W // 2, 30, "FRIDAY 27 NOVEMBER 2026", INK, 3)
    cv.text_center(W // 2, 60,
                   "DRONES AND TANKERS RAISE THE STAKES - EU SUMMIT STALLS ON UKRAINE LOAN",
                   RED, 2)

    chips = (("EUROPE 8", "EUROPE"), ("MIDDLE EAST 5", "MIDDLE EAST"),
             ("ASIA 4", "ASIA"), ("AMERICAS 3", "AMERICAS"),
             ("AFRICA 1", "AFRICA"), ("WORLD 1", "WORLD"))
    widths = [len(t) * 12 + 14 for t, _ in chips]
    x = (W - (sum(widths) + 8 * (len(widths) - 1))) // 2
    for (label, key), w in zip(chips, widths):
        cv.rect(x, 82, x + w, 104, CHIP[key])
        cv.text(x + 7, 88, label, PAPER, 2)
        x += w + 8
    cv.rect(16, 114, W - 16, 116, RULE)


# ---------------------------------------------------------------------------
# Scenes for the card image bands
# ---------------------------------------------------------------------------
def scene_kuwait(cv, x, y, w, h):
    cv.rect(x, y, x + w, y + h, (238, 226, 205))
    cv.rect(x, y + h - 12, x + w, y + h, (222, 206, 180))
    for dx, dw, dh in ((24, 26, 22), (58, 18, 30), (86, 30, 18), (126, 20, 26)):
        cv.rect(x + dx, y + h - 12 - dh, x + dx + dw, y + h - 12, (208, 196, 176))
    cv.line(x + 20, y + 8, x + 20, y + 30, INK, 2)
    cv.circle(x + 20, y + 8, 5, INK)
    cv.dashed(x + 26, y + 12, x + 74, y + h - 22, RED, 2, 6, 5)
    cv.circle(x + 78, y + h - 20, 4, RED)


def scene_hormuz(cv, x, y, w, h):
    cv.rect(x, y, x + w, y + h, WATER)
    cv.rect(x, y, x + w, y + 8, SAND)
    cv.rect(x, y + h - 8, x + w, y + h, SAND)
    cv.polygon([(x + 40, y + h - 14), (x + 104, y + h - 14), (x + 104, y + h - 20),
                (x + 98, y + h - 23), (x + 46, y + h - 23), (x + 40, y + h - 19)],
               INK)
    cv.rect(x + 84, y + h - 32, x + 98, y + h - 20, INK)
    cv.rect(x + 86, y + h - 41, x + 94, y + h - 32, INK)
    cv.circle(x + 92, y + h - 46, 3, GREY)
    cv.circle(x + 86, y + h - 52, 4, GREY)
    cv.dashed(x + 150, y + 10, x + 150, y + h - 10, RED, 2, 6, 5)
    cv.line(x + 142, y + 20, x + 158, y + 36, RED, 3)
    cv.line(x + 142, y + 36, x + 158, y + 20, RED, 3)


def scene_brussels(cv, x, y, w, h):
    cv.rect(x, y, x + w, y + h, (222, 230, 238))
    cv.polygon([(x + 30, y + h - 12), (x + 90, y + 8), (x + 150, y + h - 12)],
               (238, 242, 246))
    cv.line(x + 30, y + h - 12, x + 90, y + 8, INK, 2)
    cv.line(x + 150, y + h - 12, x + 90, y + 8, INK, 2)
    for k in range(4):
        cv.rect(x + 46 + k * 24, y + h - 12, x + 54 + k * 24, y + h - 2, INK)
    cv.line(x + 90, y + 12, x + 100, y + h - 14, RED, 3)
    for k in range(8):
        ang = -math.pi / 2 + k * math.pi / 4
        cv.circle(x + 132 + 14 * math.cos(ang), y + 18 + 14 * math.sin(ang),
                  2, (40, 60, 140))


def scene_kyiv(cv, x, y, w, h):
    cv.rect(x, y, x + w, y + h, (26, 44, 74))
    for dx, dw, dh in ((16, 12, 18), (34, 16, 26), (56, 10, 14), (72, 20, 22),
                       (98, 12, 16), (116, 18, 24), (140, 12, 18)):
        cv.rect(x + dx, y + h - dh, x + dx + dw, y + h, (38, 58, 90))
    cv.polygon([(x + 66, y + 8), (x + 78, y + 8), (x + 70, y + 22),
                (x + 80, y + 22), (x + 62, y + 42), (x + 68, y + 26),
                (x + 58, y + 26)], YELLOW)


def scene_tallinn(cv, x, y, w, h):
    cv.rect(x, y, x + w, y + h, (206, 222, 206))
    for dx, scale in ((18, 1.0), (48, 0.8), (146, 0.9), (172, 0.7)):
        cx = x + dx
        base = y + h - 8
        cv.rect(cx - 2, base - 8 * scale, cx + 2, base, (86, 104, 78))
        cv.polygon([(cx - 12 * scale, base - 8 * scale),
                    (cx + 12 * scale, base - 8 * scale),
                    (cx, base - 24 * scale)], (74, 112, 82))
        cv.polygon([(cx - 9 * scale, base - 18 * scale),
                    (cx + 9 * scale, base - 18 * scale),
                    (cx, base - 34 * scale)], (68, 104, 76))
    cv.rect(x + 20, y + h - 10, x + w - 20, y + h - 4, (120, 118, 116))
    cv.dashed(x + 96, y + h - 12, x + 96, y + 6, RED, 2, 6, 5)
    cv.rect(x + 90, y + h - 26, x + 102, y + h - 20, RED)


def scene_egypt(cv, x, y, w, h):
    cv.rect(x, y, x + w, y + h, (238, 222, 190))
    cv.rect(x, y + 8, x + w, y + h - 16, (232, 214, 178))
    cv.circle(x + w - 26, y + 18, 10, (232, 168, 72))
    cv.rect(x + 20, y + h - 16, x + w - 20, y + h - 6, (86, 84, 88))
    cv.dashed(x + 20, y + h - 11, x + w - 20, y + h - 11, (238, 232, 210), 2, 8, 6)
    cv.rect(x + 62, y + h - 26, x + 92, y + h - 14, RED)


# ---------------------------------------------------------------------------
# Story card
# ---------------------------------------------------------------------------
def news_card(cv, x, y, w, h, scene, place, region, status, headline, body,
              source):
    cv.rect(x, y, x + w, y + h, PAPER)
    cv.rect(x, y, x + w, y + 1, RULE)
    cv.rect(x, y + h - 1, x + w, y + h, RULE)
    cv.rect(x, y, x + 1, y + h, RULE)
    cv.rect(x + w - 1, y, x + w, y + h, RULE)
    scene(cv, x, y, w, 46)

    pill(cv, x + 6, y + 6, place, NAVY, PAPER, 1)
    col = {"REPORTED": GREEN, "CLAIM": (150, 92, 30), "ONGOING": BLUE}[status]
    sw = len(status) * 6 + 12
    pill(cv, x + w - 6 - sw, y + 46 - 6 - 15, status, col, PAPER, 1)

    cv.text(x + 10, y + 54, region, MUTED, 1)
    ty = y + 68
    for line in cv.wrap(headline, 23, 2):
        cv.text(x + 10, ty, line, INK, 2)
        ty += 18
    ty += 4
    for line in cv.wrap(body, 24, 4):
        cv.text(x + 10, ty, line, (60, 66, 78), 2)
        ty += 16
    cv.text(x + 10, y + h - 16, source, MUTED, 1)


def draw_cards(cv):
    w = 317
    xs = (16, 353, 690)
    rows = (122, 370)
    cards = [
        # (scene, place, region, status, headline, body, source)
        (scene_kuwait, "KUWAIT", "MIDDLE EAST - IRAN", "REPORTED",
         "Kuwait drone attack kills two Italians",
         "Italian agency ANSA reports the deaths. Iran denies involvement and offers a joint probe.",
         "ANSA - ANADOLU"),
        (scene_hormuz, "STRAIT OF HORMUZ", "MIDDLE EAST - IRAN", "CLAIM",
         "Two tankers explode near Hormuz, Guards say",
         "The IRGC says the ships used a US-backed corridor; this is not independently verified.",
         "IRGC STATEMENT - US CENTCOM"),
        (scene_brussels, "BRUSSELS", "EUROPE - UKRAINE", "REPORTED",
         "EU budget summit ends in disarray",
         "Ukraine could receive about 50bn USD next year, but leaders hold red lines.",
         "EURONEWS - WORLD RADIO"),
        (scene_kyiv, "KYIV", "EUROPE - UKRAINE", "REPORTED",
         "Zelenskyy warns of a new grid strike",
         "Ukrainian intelligence expects a large Russian attack and urges the US to press Putin.",
         "AP - WORLD RADIO"),
        (scene_tallinn, "TALLINN", "EUROPE - BALTICS", "ONGOING",
         "Estonia to close all crossings with Russia",
         "Latvia and Estonia also issued drone warnings amid reported attacks in Russia.",
         "EURONEWS - ANADOLU"),
        (scene_egypt, "EGYPT", "AFRICA - ACCIDENT", "REPORTED",
         "At least 31 dead in a highway crash",
         "The crash on an Egyptian highway was among the deadliest of the day.",
         "WORLD RADIO"),
    ]
    for i, c in enumerate(cards):
        cx = xs[i % 3]
        cy = rows[i // 3]
        news_card(cv, cx, cy, w, 240, *c)


# ---------------------------------------------------------------------------
# Numbers panel
# ---------------------------------------------------------------------------
def draw_numbers(cv):
    x0, y0, x1, y1 = 16, 628, W - 16, 690
    cv.text(x0, y0 - 17, "THE DAY IN NUMBERS", INK, 2)
    stats = (("2", "ITALIANS KILLED IN THE KUWAIT DRONE ATTACK"),
             ("50", "HOUTHI TARGETS HIT, PER THE SAUDI COALITION"),
             ("31", "DEAD IN THE EGYPTIAN HIGHWAY CRASH"),
             ("5", "ESTONIAN ROAD CROSSINGS WITH RUSSIA TO CLOSE"),
             ("27 DEC", "SERBIA HOLDS A PRESIDENTIAL ELECTION"))
    cw = (x1 - x0 - 4 * 10) // 5
    for i, (num, label) in enumerate(stats):
        cx = x0 + i * (cw + 10)
        cv.rect(cx, y0, cx + cw, y1, NAVY)
        cv.text(cx + 8, y0 + 4, num, PAPER, 3 if len(num) <= 2 else 2)
        for k, line in enumerate(cv.wrap(label, 16, 3)):
            cv.text(cx + 8, y0 + 28 + k * 11, line, (198, 208, 224), 1)


# ---------------------------------------------------------------------------
# Briefs
# ---------------------------------------------------------------------------
def draw_briefs(cv):
    x0, y0 = 16, 702
    cv.text(x0, y0, "ALSO ON FRIDAY 27 NOVEMBER", INK, 2)
    cv.rect(x0, y0 + 16, W - 16, y0 + 17, RULE)

    briefs = (
        ("7", "Yemen: coalition says it destroyed 50 Houthi targets"),
        ("8", "Paris: AFP hit by cyberattack, platform offline"),
        ("9", "US coasts: Thanksgiving storms flood roads, snarl travel"),
        ("10", "Miami: FedEx cargo jet overshoots the runway"),
        ("11", "Belgrade: students pick a chemistry professor"),
        ("12", "Islamabad: Pakistan hosts Saudi and Turkey talks"),
        ("13", "Ankara: Turkiye rejects a EU resolution on Libya"),
        ("14", "Baghdad: Trump backs a push for more state authority"),
        ("15", "UN: funding cuts force shelters for refugees to close"),
        ("16", "Bangkok: Thailand moves to pin down Myanmar mine runoff"),
        ("17", "Crimea: four Jehovah's Witnesses convicted"),
        ("18", "Ottawa: petition seeks expulsion of the US ambassador"),
    )
    col_w = (W - 32 - 24) // 2
    for i, (num, text) in enumerate(briefs):
        col = i // 6
        row = i % 6
        x = x0 + col * (col_w + 24)
        y = y0 + 26 + row * 20
        cv.text(x, y, num, RED, 1)
        for line in cv.wrap(text, 72, 1):
            cv.text(x + 20, y, line, INK, 1)


# ---------------------------------------------------------------------------
# Note
# ---------------------------------------------------------------------------
def draw_note(cv):
    cv.rect(16, 856, W - 16, 858, RULE)
    cv.text(16, 866, "HOW SURE: REPORTED = CARRIED BY WIRES, OUTLETS OR OFFICIALS.",
            (58, 64, 76), 1)
    cv.text(16, 882, "CLAIM = ONE SIDE'S ACCOUNT. ONGOING = STILL UNFOLDING.",
            (58, 64, 76), 1)
    cv.text(16, 898, "SCENES ARE DRAWN ILLUSTRATIONS, NOT PHOTOGRAPHS.",
            (58, 64, 76), 1)
    cv.text(16, 922, "DATE NOTE: COMPILED FROM BRIEFINGS DATED 27 NOVEMBER 2026.",
            MUTED, 1)
    cv.text(16, 938, "SOME EVENTS BEGAN THE DAY BEFORE AND WERE FIRST REPORTED ON FRIDAY.",
            MUTED, 1)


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


def draw_footer(cv):
    cv.rect(0, 984, W, 1024, NAVY)
    cv.text(16, 1000, "THE WORLD IN ONE DAY", PAPER, 1)
    note = "COMPILED BY AN AI AGENT FOR MAKEFUN - 27 NOVEMBER 2026"
    cv.text(W - 16 - (len(note) * 6 - 1), 1000, note, (198, 208, 224), 1)


def build():
    cv = Canvas(W, H, CREAM)
    draw_header(cv)
    draw_cards(cv)
    draw_numbers(cv)
    draw_briefs(cv)
    draw_note(cv)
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