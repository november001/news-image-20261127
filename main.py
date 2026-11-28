#!/usr/bin/env python3
"""Sum up 27 November world news in one 1024x1024 PNG.

Standard library only. No network, no randomness, no timestamps: every run
produces identical bytes. All news content is static data in this file.
"""
import math
import os
import struct
import zlib

W = 1024
H = 1024

# Palette
NAVY = (16, 36, 66)
WHITE = (255, 255, 255)
INK = (30, 30, 30)
PANEL_BG = (236, 240, 245)
PANEL_EDGE = (120, 130, 145)
SMOKE = (70, 70, 74)
REFINERY = (60, 64, 72)
GROUND = (150, 150, 155)
FLAME_O = (255, 140, 0)
FLAME_Y = (255, 215, 60)
RED = (200, 30, 30)
LAND = (222, 205, 160)
LAND_EDGE = (150, 120, 70)
MISSILE = (150, 20, 20)
LEFT_C = (50, 110, 200)
RIGHT_C = (230, 120, 40)
CENTRIST_C = (250, 200, 40)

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


def draw_title(cv):
    cv.rect(0, 0, W, 200, NAVY)
    cv.text_center(W // 2, 40, "ESCALATION IN THE GULF", WHITE, 6)
    cv.text_center(W // 2, 120, "A GRID UNDER THREAT, A HUNG PARLIAMENT", WHITE, 3)
    cv.text_center(W // 2, 162, "WORLD NEWS - 27 NOVEMBER", (180, 200, 230), 2)


def draw_panel_1(cv):
    # Panel 1 (lead story): Houthi attacks on Saudi energy sites.
    x0, y0, x1, y1 = 20, 220, 1004, 640
    cv.rect(x0, y0, x1, y1, PANEL_BG)
    cv.frame(x0, y0, x1, y1, PANEL_EDGE)
    cv.text(36, 232, "1. HOUTHI ATTACKS ON SAUDI ENERGY SITES", INK, 2)

    # Small Arabian Peninsula outline (normalized points mapped into a box).
    ox, oy, sx, sy = 60, 275, 320, 340
    outline = [(0.30, 0.00), (0.42, 0.05), (0.50, 0.20), (0.62, 0.33),
               (0.75, 0.45), (0.88, 0.60), (0.95, 0.78), (0.78, 0.95),
               (0.55, 1.00), (0.40, 0.80), (0.25, 0.62), (0.12, 0.55),
               (0.18, 0.35), (0.20, 0.18)]
    pts = [(ox + u * sx, oy + v * sy) for u, v in outline]
    cv.polygon(pts, LAND)
    for k in range(len(pts)):
        a = pts[k]
        b = pts[(k + 1) % len(pts)]
        cv.line(a[0], a[1], b[0], b[1], LAND_EDGE, 2)
    # Marker for the Saudi energy sites.
    cv.circle(236, 486, 10, WHITE)
    cv.circle(236, 486, 8, RED)
    cv.text(40, 596, "SAUDI ARABIA", INK, 2)

    # Refinery silhouette with flare, flame and smoke.
    cv.rect(500, 600, 1000, 612, GROUND)
    cv.rect(560, 530, 630, 600, REFINERY)
    cv.rect(650, 510, 720, 600, REFINERY)
    cv.rect(740, 520, 810, 600, REFINERY)
    cv.rect(560, 585, 960, 595, REFINERY)
    cv.rect(640, 490, 652, 600, REFINERY)
    cv.rect(880, 440, 892, 600, REFINERY)
    cv.rect(840, 585, 880, 595, REFINERY)
    cv.polygon([(874, 440), (898, 440), (886, 372)], FLAME_O)
    cv.polygon([(881, 440), (891, 440), (886, 402)], FLAME_Y)
    cv.circle(886, 350, 18, SMOKE)
    cv.circle(872, 308, 26, SMOKE)
    cv.circle(900, 268, 32, SMOKE)
    cv.circle(866, 250, 22, SMOKE)
    cv.text(560, 618, "SAUDI ENERGY SITE", INK, 2)


def draw_panel_2(cv):
    # Panel 2: Russia preparing a new strike on the power grid.
    x0, y0, x1, y1 = 20, 660, 500, 1010
    cv.rect(x0, y0, x1, y1, PANEL_BG)
    cv.frame(x0, y0, x1, y1, PANEL_EDGE)
    cv.text(36, 672, "2. UKRAINE: RUSSIA PREPARING", INK, 2)
    cv.text(36, 690, "A NEW STRIKE ON THE POWER GRID", INK, 2)

    cv.rect(40, 970, 480, 976, GROUND)
    pylon_x = [80, 170, 260, 350, 440]
    for x in pylon_x:
        cv.line(x - 18, 970, x, 830, INK, 3)
        cv.line(x + 18, 970, x, 830, INK, 3)
        cv.line(x - 11, 900, x + 11, 900, INK, 3)
        cv.line(x - 14, 935, x + 14, 935, INK, 3)
    for a, b in zip(pylon_x[:-1], pylon_x[1:]):
        cv.line(a, 832, b, 832, INK, 2)

    # Red warning triangle with exclamation mark.
    cv.polygon([(250, 716), (296, 790), (204, 790)], RED)
    cv.polygon([(250, 738), (280, 784), (220, 784)], WHITE)
    cv.rect(245, 750, 255, 770, INK)
    cv.rect(245, 773, 255, 781, INK)

    # Missile arc coming from the east toward the grid.
    p0 = (480.0, 724.0)
    ctrl = (400.0, 650.0)
    p2 = (300.0, 798.0)
    steps = 240
    prev = p0
    for i in range(1, steps + 1):
        t = i / steps
        mt = 1 - t
        x = mt * mt * p0[0] + 2 * mt * t * ctrl[0] + t * t * p2[0]
        y = mt * mt * p0[1] + 2 * mt * t * ctrl[1] + t * t * p2[1]
        cv.line(prev[0], prev[1], x, y, MISSILE, 4)
        prev = (x, y)
    dx, dy = p2[0] - ctrl[0], p2[1] - ctrl[1]
    norm = math.hypot(dx, dy)
    dx, dy = dx / norm, dy / norm
    nx, ny = -dy, dx
    tip = (p2[0] + dx * 12, p2[1] + dy * 12)
    cv.polygon([tip, (p2[0] + nx * 9, p2[1] + ny * 9),
                (p2[0] - nx * 9, p2[1] - ny * 9)], MISSILE)


def seat_layout():
    """130 seats in a semicircle, ordered left to right."""
    cx, cy = 764.0, 940.0
    radii = [120, 150, 180, 210]
    counts = [24, 29, 35, 42]
    assert sum(counts) == 130
    seats = []
    for r, n in zip(radii, counts):
        for k in range(n):
            theta = math.pi - k * math.pi / (n - 1)
            seats.append((theta, r, cx + r * math.cos(theta), cy - r * math.sin(theta)))
    seats.sort(key=lambda s: (-s[0], s[1]))
    return seats, cx, cy


def draw_panel_3(cv):
    # Panel 3: New Zealand election ends with no majority.
    x0, y0, x1, y1 = 524, 660, 1004, 1010
    cv.rect(x0, y0, x1, y1, PANEL_BG)
    cv.frame(x0, y0, x1, y1, PANEL_EDGE)
    cv.text(540, 672, "3. NEW ZEALAND: ELECTION ENDS", INK, 2)
    cv.text(540, 690, "WITH NO MAJORITY", INK, 2)

    seats, cx, cy = seat_layout()
    # Majority line: boundary after the 66th seat counted from the left.
    theta_b = (seats[65][0] + seats[66][0]) / 2.0
    ex = cx + 228 * math.cos(theta_b)
    ey = cy - 228 * math.sin(theta_b)
    ix = cx + 100 * math.cos(theta_b)
    iy = cy - 100 * math.sin(theta_b)

    for idx, (_, _, sx, sy) in enumerate(seats):
        if idx < 58:
            color = LEFT_C
        elif idx < 65:
            color = CENTRIST_C
            cv.circle(sx, sy, 10, INK)
        else:
            color = RIGHT_C
        cv.circle(sx, sy, 7, color)

    cv.line(ix, iy, ex, ey, INK, 3)
    cv.text_center(764, 962, "130 SEATS: 58 LEFT 7 CENTRIST 65 RIGHT", INK, 2)
    cv.text_center(764, 982, "LINE = 66 SEATS (MAJORITY)", INK, 2)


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
    draw_title(cv)
    draw_panel_1(cv)
    draw_panel_2(cv)
    draw_panel_3(cv)
    return png_bytes(W, H, cv.px)


def write_output(data):
    """Write to /output/entry.png; fall back to ./output/entry.png if not allowed."""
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
