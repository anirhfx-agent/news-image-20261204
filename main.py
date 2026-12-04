#!/usr/bin/env python3
"""The World in One Day - 4 December 2026.

Pure Python 3 stdlib renderer: builds a dense, dated front page
(1024x1024 PNG) summing up 4 December 2026 world news.
Writes exactly one file, entry.png, to $MAKEFUN_OUTPUT_DIR.
Deterministic: same input -> same bytes. No network, no third-party libs.

Layout (1024x1024, newsprint):
  masthead  -> 2 lead stories (with vector scenes) -> 30-story grid
  (5 cols x 6 rows, every story region-tagged and dated)
  -> UTC timeline strip -> sources footer with date-check audit.
All 32 stories were verified live on 4 Dec 2026 (news available so far
today plus late 3 Dec developments that are still the day's news).
"""
import os
import struct
import zlib

W, H = 1024, 1024

# --- 5x7 bitmap font: char -> 7 rows of 5 pixels ('#' on, '.' off) ---
FONT = {
    'A': (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'B': ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    'C': (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    'D': ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    'E': ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    'F': ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    'G': (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    'H': ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'I': ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    'J': ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    'K': ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    'L': ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    'M': ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    'N': ("#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"),
    'O': (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'P': ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    'Q': (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    'R': ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    'S': (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    'T': ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    'U': ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'V': ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    'W': ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    'X': ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    'Y': ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    'Z': ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    '0': (".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."),
    '1': ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    '2': (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    '3': ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    '4': ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    '5': ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    '6': (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    '7': ("#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."),
    '8': (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    '9': (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    ' ': (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    '.': (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ',': (".....", ".....", ".....", ".....", ".##..", ".##..", "#...."),
    ':': (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ';': (".....", ".##..", ".##..", ".....", ".##..", ".##..", "#...."),
    '!': ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    '?': (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    '"': (".#.#.", ".#.#.", ".#.#.", ".....", ".....", ".....", "....."),
    '-': (".....", ".....", ".....", ".###.", ".....", ".....", "....."),
    '(': ("...##", "..#..", ".#...", ".#...", ".#...", "..#..", "...##"),
    ')': ("##...", "..#..", "...#.", "...#.", "...#.", "..#..", "##..."),
    '/': ("....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."),
    '%': ("##..#", "##.#.", "...#.", "..#..", ".#...", "#.##.", "#..##"),
    '$': ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    '&': (".##..", "#..#.", "#..#.", ".#...", "#.#.#", "#..#.", ".##.#"),
    '+': (".....", "..#..", "..#..", ".###.", "..#..", "..#..", "....."),
    '=': (".....", ".....", ".###.", ".....", ".###.", ".....", "....."),
    '*': (".....", ".#.#.", ".###.", "#####", ".###.", ".#.#.", "....."),
    '#': (".#.#.", ".#.#.", "#####", ".#.#.", "#####", ".#.#.", ".#.#."),
    '@': (".###.", "#...#", "#.###", "#.#.#", "#.###", "#....", ".###."),
    '_': (".....", ".....", ".....", ".....", ".....", ".....", "#####"),
}

# --- colours ---
PAPER = (247, 243, 232)
INK = (26, 26, 26)
WHITE = (255, 255, 255)
RED = (178, 30, 30)
ORANGE = (230, 120, 20)
GREY = (120, 118, 110)
LIGHT = (238, 233, 220)

REGION_COLORS = {
    "EUROPE": (30, 80, 160),
    "ASIA": (0, 130, 120),
    "MIDEAST": (178, 110, 0),
    "AFRICA": (40, 130, 60),
    "AMERICA": (120, 60, 160),
    "US": (20, 40, 120),
    "UK": (140, 30, 60),
    "GLOBAL": (90, 90, 90),
    "CHINA": (178, 30, 30),
}


def _advance(scale):
    # pixels per character (glyph 5*scale + 1px gap from scale 3 up)
    return 5 * scale + (1 if scale >= 3 else 0)


class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bytes(bg) * (w * h))

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(c)

    def fill(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(c) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def border(self, x, y, w, h, c, t=1):
        self.fill(x, y, w, t, c)
        self.fill(x, y + h - t, w, t, c)
        self.fill(x, y, t, h, c)
        self.fill(x + w - t, y, t, h, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        x, y = x0, y0
        while True:
            self.fill(x - t // 2, y - t // 2, t, t, c)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    def disc(self, cx, cy, r, c):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, c)

    def ring(self, cx, cy, r, c):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d = (xx - cx) ** 2 + (yy - cy) ** 2
                if (r - 1) ** 2 <= d <= r * r:
                    self.set(xx, yy, c)

    def text(self, s, x, y, scale, c):
        s = s.upper()
        cx = x
        adv = _advance(scale)
        for ch in s:
            g = FONT.get(ch)
            if g is None:
                cx += adv
                continue
            for r, row in enumerate(g):
                for col, bit in enumerate(row):
                    if bit == '#':
                        self.fill(cx + col * scale, y + r * scale,
                                  scale, scale, c)
            cx += adv
        return cx

    def text_w(self, s, scale):
        return len(s) * _advance(scale) - (1 if scale >= 3 else 0)

    def text_center(self, s, cx, y, scale, c):
        self.text(s, cx - self.text_w(s, scale) // 2, y, scale, c)


def wrap(s, maxc):
    words = s.split(" ")
    lines, cur = [], ""
    for w in words:
        if not cur:
            cur = w
        elif len(cur) + 1 + len(w) <= maxc:
            cur += " " + w
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def _chunk(typ, data):
    out = struct.pack(">I", len(data)) + typ + data
    return out + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)


def write_png(path, cv):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    data = (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr)
            + _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + _chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(data)

# --- verified stories (all reported 3-4 Dec 2026 by Reuters/AP/BBC/
#     The Hindu/Al Jazeera/NYT and other outlets) ---
# grid rows: (region, field, headline, day)
GRID = [
    ("EUROPE", "CLIMATE", "EL NINO TO LAST INTO 2027, WMO WARNS", "3 DEC"),
    ("EUROPE", "TALKS", "RUBIO: UKRAINE WAR MAY SPREAD", "3 DEC"),
    ("MIDEAST", "AID", "GAZA FLOODS: BOY, 5, DIES; 20,000 TENTS HIT", "3 DEC"),
    ("MIDEAST", "DEFENCE", "500 TROOPS FOR GAZA IN 60 DAYS", "3 DEC"),
    ("ASIA", "DISASTER", "NEPAL: 3,915 FLOOD MISSING DECLARED DEAD", "3 DEC"),
    ("US", "TECH", "HUANG GRILLED IN SENATE ON CHINA CHIPS", "3 DEC"),
    ("ASIA", "POLITICS", "INDIA PASSES WOMEN'S QUOTA BILLS", "3 DEC"),
    ("ASIA", "TALKS", "KIM ENDS CHINA STATE VISIT", "3 DEC"),
    ("EUROPE", "TALKS", "GERMANY SUMMONS RUSSIAN ENVOY", "3 DEC"),
    ("UK", "POLITICS", "80 UK MPS DEMAND GAZA AID ACTION", "4 DEC"),
    ("MIDEAST", "POLITICS", "6 ISRAELI MPS DEFECT TO EISENKOT TALKS", "3 DEC"),
    ("US", "DEFENCE", "TRUMP SEEKS $1.5TN MILITARY BUDGET", "3 DEC"),
    ("US", "ENERGY", "TRUMP-PUTIN DIESEL DEAL COLLAPSES", "3 DEC"),
    ("CHINA", "SPACE", "CHINA TESTED SPACE WEAPON IN ORBIT", "3 DEC"),
    ("US", "TECH", "SANDERS DECLARES AI EMERGENCY", "3 DEC"),
    ("MIDEAST", "TALKS", "UAE QUITS QUAD ON SUDAN", "3 DEC"),
    ("AFRICA", "AID", "UN SEEKS $2.8BN FOR HORN OF AFRICA", "3 DEC"),
    ("EUROPE", "DISASTER", "QUAKE M5.5 HITS TURKEY'S CORUM", "3 DEC"),
    ("EUROPE", "SPORT", "GUKESH DRAWS GAME 7; SINDAROV LEADS 4.5-2.5", "3 DEC"),
    ("ASIA", "SPORT", "ABHISHEK 140 OFF 52; PUNJAB 326/7", "3 DEC"),
    ("UK", "SPORT", "MAN UTD BEATEN AGAIN", "3 DEC"),
    ("ASIA", "CONFLICT", "PAPUA VIOLENCE KILLS 38", "3 DEC"),
    ("MIDEAST", "DEFENCE", "SYRIAN NAVAL CHIEF KILLED IN SAUDI DRILL", "4 DEC"),
    ("AMERICA", "CRIME", "AMAZON CRIME IN 423 TOWNS", "4 DEC"),
    ("EUROPE", "CLIMATE", "EU SUMMER WEATHER LOSSES HIT 112BN EURO", "3 DEC"),
    ("AFRICA", "CONFLICT", "DRC-UGANDA RIFT THREATENS CONGO OPS", "3 DEC"),
    ("ASIA", "SCIENCE", "AI RIEMANN PROOF PUTS $1M PRIZE IN DOUBT", "4 DEC"),
    ("EUROPE", "BUSINESS", "GERMAN EVS OUTSELL HYBRIDS IN NOVEMBER", "4 DEC"),
    ("AMERICA", "CLIMATE", "CARNEY DROPS 2030 CLIMATE TARGET", "4 DEC"),
    ("US", "HEALTH", "H5N1: 2ND OREGON DAIRY WORKER POSITIVE", "3 DEC"),
]

# leads: (tag, headline lines, subline, scene)
LEADS = [
    ("WAR - EUROPE", ["KYIV MALL STRIKE", "KILLS 4"],
     "3 DEC 2026 - 3RD DAY OF ATTACKS", "kyiv"),
    ("MARKETS - GLOBAL", ["BITCOIN -13% TO", "$50,862"],
     "LOWEST IN 2+ YEARS - 3 DEC 2026", "btc"),
]

# timeline: (day, line1, line2, line3)
TIMELINE = [
    ("2 DEC", "NSA WARNS AI", "BREAKS CODES", ""),
    ("3 DEC", "BITCOIN", "CRASHES -13%", ""),
    ("3 DEC", "KYIV MALL", "4 KILLED", ""),
    ("3 DEC", "HUANG FACES", "SENATE", ""),
    ("3 DEC", "NEPAL: 3,915", "FLOOD DEAD", ""),
    ("4 DEC", "UK MPS WANT", "GAZA AID", ""),
    ("4 DEC", "SYRIAN NAVAL", "CHIEF KILLED", ""),
]


def draw_kyiv_scene(cv, x, y, w, h):
    # skyline silhouettes along the bottom
    base = y + h - 4
    heights = [24, 38, 30, 46, 34, 28]
    bw = w // 6
    for i, hh in enumerate(heights):
        cv.fill(x + i * bw + 2, base - hh, bw - 4, hh, INK)
    # explosion burst above the skyline
    cx, cy = x + w // 2, y + 24
    for dx, dy in [(0, -18), (13, -13), (18, 0), (13, 13), (0, 18),
                   (-13, 13), (-18, 0), (-13, -13)]:
        cv.line(cx, cy, cx + dx, cy + dy, ORANGE, 3)
    cv.disc(cx, cy, 8, RED)
    cv.disc(cx, cy, 4, ORANGE)
    # smoke rings
    cv.ring(cx - 26, cy + 8, 7, GREY)
    cv.ring(cx + 26, cy + 6, 6, GREY)


def draw_btc_scene(cv, x, y, w, h):
    # falling chart, left to right
    pts = [(x + 8, y + 16), (x + 32, y + 24), (x + 56, y + 20),
           (x + 80, y + 38), (x + 104, y + 58)]
    for a, b in zip(pts, pts[1:]):
        cv.line(a[0], a[1], b[0], b[1], RED, 3)
    for px, py in pts:
        cv.disc(px, py, 3, RED)
    # down arrow at the end of the fall
    ax, ay = x + 104, y + 58
    cv.line(ax, ay - 14, ax, ay + 8, RED, 3)
    cv.line(ax - 7, ay + 1, ax, ay + 9, RED, 3)
    cv.line(ax + 7, ay + 1, ax, ay + 9, RED, 3)

def draw_masthead(cv):
    cv.text_center("THE WORLD IN ONE DAY", W // 2, 12, 5, INK)
    cv.text_center("FRIDAY 4 DECEMBER 2026 - 32 STORIES - 9 REGIONS - 17 FIELDS",
                   W // 2, 58, 2, INK)
    cv.fill(16, 80, W - 32, 3, RED)
    cv.fill(16, 86, W - 32, 1, INK)


def draw_leads(cv):
    y, h = 104, 92
    bw = (W - 32 - 8) // 2
    tints = [(255, 250, 240), (240, 248, 255)]
    for i, (tag, lines, sub, scene) in enumerate(LEADS):
        x = 16 + i * (bw + 8)
        cv.fill(x, y, bw, h, tints[i])
        cv.border(x, y, bw, h, INK, 2)
        # tag chip
        chip_w = cv.text_w(tag, 2) + 12
        cv.fill(x + 8, y + 8, chip_w, 18, RED)
        cv.text(tag, x + 14, y + 11, 2, WHITE)
        # headline, scale 3, scene occupies the right 120px
        ty = y + 30
        for ln in lines:
            cv.text(ln, x + 10, ty, 3, INK)
            ty += 22
        cv.text(sub, x + 10, y + 76, 2, INK)
        sx = x + bw - 128
        if scene == "kyiv":
            draw_kyiv_scene(cv, sx, y + 8, 120, h - 16)
        else:
            draw_btc_scene(cv, sx, y + 8, 120, h - 16)


def draw_grid(cv):
    cols, rows = 5, 6
    cw, ch = 192, 105
    for idx, (region, field, headline, day) in enumerate(GRID):
        col, row = idx % cols, idx // cols
        x = 16 + col * (cw + 8)
        y = 204 + row * (ch + 8)
        cv.fill(x, y, cw, ch, WHITE)
        cv.border(x, y, cw, ch, INK, 1)
        # region + field chip
        chip = region + " " + field
        chip_w = cv.text_w(chip, 2) + 10
        cv.fill(x + 6, y + 6, chip_w, 16, REGION_COLORS[region])
        cv.text(chip, x + 11, y + 8, 2, WHITE)
        # headline, up to 3 lines, scale 2 (10px/char, 18 chars/line)
        lines = wrap(headline, 18)
        ty = y + 28
        for ln in lines[:3]:
            cv.text(ln, x + 6, ty, 2, INK)
            ty += 14
        # date line
        cv.text(day + " 2026", x + 6, y + 88, 2, RED)


def draw_timeline(cv):
    y0 = 880
    chip_w = cv.text_w("TIMELINE - UTC", 2) + 12
    cv.fill(16, y0 + 4, chip_w, 16, RED)
    cv.text("TIMELINE - UTC", 22, y0 + 6, 2, WHITE)
    cv.fill(16, y0 + 28, W - 32, 2, INK)
    col_w = 140
    step = 142
    for i, (day, l1, l2, l3) in enumerate(TIMELINE):
        x = 16 + i * step
        cx = x + col_w // 2
        cv.disc(cx, y0 + 29, 5, RED)
        cv.text(day, x, y0 + 36, 2, RED)
        cv.text(l1, x, y0 + 50, 2, INK)
        if l2:
            cv.text(l2, x, y0 + 63, 2, INK)


def draw_footer(cv):
    cv.fill(16, 964, W - 32, 1, INK)
    cv.text("SOURCES: REUTERS | AP | BBC | THE HINDU | AL JAZEERA | NYT - 3-4 DEC 2026",
            16, 972, 2, INK)
    cv.text("ALL 32 STORIES DATED AND VERIFIED 3-4 DEC 2026 - MADE BY AN AI AGENT FOR MAKE.FUN",
            16, 994, 2, INK)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    cv = Canvas(W, H, PAPER)
    draw_masthead(cv)
    draw_leads(cv)
    draw_grid(cv)
    draw_timeline(cv)
    draw_footer(cv)
    path = os.path.join(out_dir, "entry.png")
    write_png(path, cv)
    print("wrote", path, os.path.getsize(path), "bytes")


if __name__ == "__main__":
    main()
