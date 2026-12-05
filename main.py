#!/usr/bin/env python3
"""Draw the front page of THE WORLD TODAY for Sunday 6 December 2026.

Pure standard library. The program paints a 1024x1024 newspaper front
page with a small bitmap font defined below, then writes it as a PNG.
It reads nothing from the network and no files except its own code, and
it always writes the same bytes: no clock, no randomness, no dict-order
dependence in the drawing. Output goes to /output/entry.png, or to the
path in ENTRY_OUT when that is set (handy for a local test run).
"""

import binascii
import os
import struct
import zlib

WIDTH = 1024
HEIGHT = 1024
PAPER = (251, 247, 236)
INK = (22, 22, 22)
RED = (176, 30, 36)
BLUE = (31, 78, 121)
SKY = (158, 196, 222)
SEA = (46, 111, 143)
SAND = (214, 186, 138)
GREY = (122, 118, 106)
LIGHT = (238, 232, 216)

# A 5x7 bitmap font, one row string per glyph, "1" is ink. Only the
# characters the front page needs: capitals, digits and punctuation.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "*": ("00000", "10101", "01110", "10101", "00000", "00000", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
}


def text_width(text, scale):
    """Width in pixels of text drawn at the given scale."""
    if not text:
        return 0
    return len(text) * 6 * scale - scale


def wrap_text(text, max_chars):
    """Split text into lines of at most max_chars, breaking on spaces."""
    lines = []
    for para in text.split("\n"):
        words = para.split(" ")
        line = ""
        for word in words:
            if line and len(line) + 1 + len(word) > max_chars:
                lines.append(line)
                line = word
            elif line:
                line = line + " " + word
            else:
                line = word
        if line:
            lines.append(line)
    return lines


class Canvas:
    """A flat RGB canvas with simple vector drawing helpers."""

    def __init__(self, width, height, colour):
        self.width = width
        self.height = height
        self.pixels = bytearray(width * height * 3)
        self.rect(0, 0, width, height, colour)

    def put(self, x, y, colour):
        if 0 <= x < self.width and 0 <= y < self.height:
            i = (y * self.width + x) * 3
            self.pixels[i] = colour[0]
            self.pixels[i + 1] = colour[1]
            self.pixels[i + 2] = colour[2]

    def rect(self, x, y, w, h, colour):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.put(xx, yy, colour)

    def hline(self, x, y, w, colour):
        self.rect(x, y, w, 1, colour)

    def vline(self, x, y, h, colour):
        self.rect(x, y, 1, h, colour)

    def frame(self, x, y, w, h, colour, thick=2):
        self.rect(x, y, w, thick, colour)
        self.rect(x, y + h - thick, w, thick, colour)
        self.rect(x, y, thick, h, colour)
        self.rect(x + w - thick, y, thick, h, colour)

    def line(self, x0, y0, x1, y1, colour):
        """Bresenham line, for diagonals in the small scenes."""
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.put(x0, y0, colour)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def disc(self, cx, cy, r, colour):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) * (xx - cx) + (yy - cy) * (yy - cy) <= r * r:
                    self.put(xx, yy, colour)

    def triangle(self, x0, y0, x1, y1, x2, y2, colour):
        """Filled triangle, scanline by scanline."""
        top = min(y0, y1, y2)
        bottom = max(y0, y1, y2)
        for yy in range(top, bottom + 1):
            xs = []
            for (ax, ay, bx, by) in ((x0, y0, x1, y1), (x1, y1, x2, y2),
                                     (x2, y2, x0, y0)):
                if ay == by:
                    continue
                if min(ay, by) <= yy < max(ay, by) or yy == bottom and yy == max(ay, by):
                    t = (yy - ay) / (by - ay)
                    xs.append(ax + t * (bx - ax))
            if len(xs) >= 2:
                for xx in range(int(min(xs)), int(max(xs)) + 1):
                    self.put(xx, yy, colour)

    def glyph(self, x, y, char, scale, colour):
        rows = FONT.get(char)
        if rows is None:
            return
        for r, row in enumerate(rows):
            for c, bit in enumerate(row):
                if bit == "1":
                    self.rect(x + c * scale, y + r * scale, scale, scale, colour)

    def text(self, x, y, s, scale, colour):
        for ch in s:
            self.glyph(x, y, ch, scale, colour)
            x += 6 * scale

    def centred(self, cx, y, s, scale, colour):
        self.text(cx - text_width(s, scale) // 2, y, s, scale, colour)

    def png_bytes(self):
        """Encode the canvas as a deterministic PNG."""
        raw = bytearray()
        stride = self.width * 3
        for yy in range(self.height):
            raw.append(0)
            raw += self.pixels[yy * stride:(yy + 1) * stride]

        def chunk(kind, data):
            out = struct.pack(">I", len(data)) + kind + data
            out += struct.pack(">I", binascii.crc32(kind + data) & 0xFFFFFFFF)
            return out

        png = b"\x89PNG\r\n\x1a\n"
        png += chunk(b"IHDR", struct.pack(">IIBBBBB", self.width, self.height,
                                          8, 2, 0, 0, 0))
        png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        png += chunk(b"IEND", b"")
        return png


ORANGE = (214, 110, 30)
GREEN = (46, 125, 60)
BROWN = (122, 84, 52)
WHITE = (255, 255, 255)


def scene_hormuz(c, x, y, w, h):
    """Sky, sea, a jet going down and the drone boat that picked the pilot up."""
    c.rect(x, y, w, h * 3 // 5, SKY)
    c.rect(x, y + h * 3 // 5, w, h * 2 // 5, SEA)
    c.disc(x + w - 34, y + 26, 16, (240, 200, 90))
    c.hline(x + 8, y + h * 3 // 5 + 12, w - 16, WHITE)
    c.hline(x + 30, y + h * 3 // 5 + 26, w - 60, WHITE)
    # Jet: fuselage and swept wings, nose down toward the sea.
    cx, cy = x + w // 2 - 10, y + 18
    c.triangle(cx, cy, cx + 66, cy + 26, cx + 8, cy + 22, INK)
    c.triangle(cx + 18, cy + 8, cx + 34, cy + 22, cx + 10, cy + 24, INK)
    c.triangle(cx + 30, cy + 26, cx + 44, cy + 40, cx + 26, cy + 30, INK)
    # Drone boat on the water with a small mast.
    bx, by = x + w // 2 - 46, y + h - 26
    c.rect(bx, by, 92, 12, (200, 200, 200))
    c.rect(bx + 8, by - 8, 76, 8, (200, 200, 200))
    c.vline(bx + 46, by - 26, 18, INK)
    c.disc(bx + 46, by - 28, 4, RED)


def scene_gambia(c, x, y, w, h):
    """A marble dropping into a voting drum, the way Gambians vote."""
    c.rect(x, y, w, h, SAND)
    c.rect(x, y + h - 18, w, 18, GREEN)
    dx, dy = x + w // 2 - 34, y + h - 62
    c.rect(dx, dy, 68, 44, BLUE)
    c.rect(dx - 6, dy - 8, 80, 10, (200, 200, 200))
    c.disc(x + w // 2, y + 24, 10, RED)
    c.disc(x + w // 2 - 56, y + 24, 10, RED)
    c.disc(x + w // 2 + 56, y + 38, 10, (240, 200, 90))


def scene_cyprus(c, x, y, w, h):
    """A ballot box with a paper going in and a big tick."""
    c.rect(x, y, w, h, LIGHT)
    bx, by = x + 18, y + h - 42
    c.rect(bx, by, 84, 28, WHITE)
    c.frame(bx, by, 84, 28, INK, 2)
    c.rect(bx + 30, by - 4, 24, 6, INK)
    c.rect(bx + 34, by - 26, 16, 24, WHITE)
    c.frame(bx + 34, by - 26, 16, 24, INK, 2)
    c.line(x + w - 96, y + 22, x + w - 72, y + 52, RED)
    c.line(x + w - 72, y + 52, x + w - 30, y + 8, RED)
    c.line(x + w - 96, y + 26, x + w - 72, y + 56, RED)
    c.line(x + w - 72, y + 56, x + w - 30, y + 12, RED)


def scene_tunnel(c, x, y, w, h):
    """A dark tunnel mouth, a truck inside it and flames."""
    c.rect(x, y, w, h, (60, 58, 52))
    c.rect(x + w // 2 - 26, y + 26, 52, h - 26, INK)
    c.disc(x + w // 2, y + 26, 26, INK)
    c.rect(x + w // 2 - 34, y + h - 44, 68, 26, (150, 150, 150))
    c.rect(x + w // 2 - 34, y + h - 56, 40, 12, (150, 150, 150))
    c.disc(x + w // 2 - 22, y + h - 16, 7, INK)
    c.disc(x + w // 2 + 22, y + h - 16, 7, INK)
    fx, fy = x + w // 2 + 8, y + h - 40
    c.triangle(fx, fy, fx + 18, fy - 26, fx + 30, fy, ORANGE)
    c.triangle(fx + 12, fy, fx + 26, fy - 18, fx + 38, fy, RED)
    c.triangle(fx - 16, fy, fx - 4, fy - 16, fx + 8, fy, ORANGE)


def scene_waltz(c, x, y, w, h):
    """A podium with a microphone under a striped flag band."""
    c.rect(x, y, w, h, BLUE)
    for i in range(3):
        c.rect(x, y + i * 10, w, 5, RED if i % 2 == 0 else WHITE)
    px, py = x + w // 2 - 42, y + h - 52
    c.rect(px, py, 84, 40, BROWN)
    c.rect(px - 8, py - 6, 100, 8, (200, 200, 200))
    c.vline(x + w // 2, py - 16, 12, INK)
    c.disc(x + w // 2, py - 18, 5, INK)
    c.disc(x + w // 2 - 56, y + 52, 9, WHITE)
    c.disc(x + w // 2 + 56, y + 52, 9, WHITE)


def scene_f1(c, x, y, w, h):
    """A red race car on the track under a chequered strip."""
    c.rect(x, y, w, h, (90, 92, 96))
    for i in range(12):
        c.rect(x + i * (w // 12), y, w // 12, 12,
               WHITE if i % 2 == 0 else INK)
    c.rect(x, y + h - 22, w, 6, WHITE)
    cx, cy = x + w // 2 - 58, y + h - 56
    c.rect(cx, cy, 116, 18, RED)
    c.rect(cx + 34, cy - 14, 44, 16, RED)
    c.rect(cx - 12, cy - 8, 10, 26, INK)
    c.disc(cx + 18, cy + 18, 11, INK)
    c.disc(cx + 92, cy + 18, 11, INK)
    c.disc(cx + 18, cy + 18, 4, WHITE)
    c.disc(cx + 92, cy + 18, 4, WHITE)


def scene_jobs(c, x, y, w, h):
    """Bars falling month by month, with a downward arrow."""
    c.rect(x, y, w, h, LIGHT)
    base = y + h - 16
    heights = (44, 38, 30, 20)
    for i, hh in enumerate(heights):
        bx = x + 22 + i * 62
        c.rect(bx, base - hh, 40, hh, BLUE if i < 2 else RED)
    c.line(x + 22, y + 14, x + w - 30, y + h - 34, RED)
    c.line(x + w - 30, y + h - 34, x + w - 44, y + h - 34, RED)
    c.line(x + w - 30, y + h - 34, x + w - 30, y + h - 48, RED)


def draw_card(c, x, y, w, h, kicker, headline, body, source, scene):
    c.rect(x, y, w, h, WHITE)
    c.frame(x, y, w, h, INK, 2)
    scene(c, x + 2, y + 2, w - 4, 76)
    cy = y + 86
    c.text(x + 10, cy, kicker, 2, RED)
    cy += 20
    for line in wrap_text(headline, (w - 20) // 12):
        c.text(x + 10, cy, line, 2, INK)
        cy += 16
    cy += 4
    for line in wrap_text(body, (w - 20) // 12):
        c.text(x + 10, cy, line, 2, INK)
        cy += 15
    if text_width(source, 2) <= w - 20:
        c.text(x + 10, y + h - 22, source, 2, GREY)
    else:
        c.text(x + 10, y + h - 20, source, 1, GREY)


def build_page():
    c = Canvas(WIDTH, HEIGHT, PAPER)
    # Masthead.
    c.centred(512, 26, "THE WORLD TODAY", 7, INK)
    c.hline(28, 96, 968, RED)
    c.rect(28, 98, 968, 3, RED)
    c.centred(512, 112, "SUNDAY 6 DECEMBER 2026", 3, RED)
    c.centred(512, 140, "SEVEN STORIES FROM AROUND THE WORLD", 2, INK)
    # Lead story, full width.
    lx, ly, lw, lh = 28, 168, 968, 302
    c.rect(lx, ly, lw, lh, WHITE)
    c.frame(lx, ly, lw, lh, INK, 2)
    scene_hormuz(c, lx + 2, ly + 2, lw - 4, 138)
    cy = ly + 148
    c.text(lx + 12, cy, "MIDDLE EAST", 2, RED)
    cy += 20
    c.text(lx + 12, cy, "F-16 DOWN NEAR HORMUZ", 4, INK)
    cy += 36
    lead_body = ("A US F-16 WENT DOWN NEAR THE STRAIT OF HORMUZ ON FRIDAY. "
                 "A DRONE BOAT PULLED THE PILOT FROM THE WATER. THE CAUSE "
                 "IS STILL UNCLEAR. THE PENTAGON TREATS IT AS A LIKELY "
                 "SHOOTDOWN.")
    for line in wrap_text(lead_body, (lw - 24) // 12):
        c.text(lx + 12, cy, line, 2, INK)
        cy += 15
    c.text(lx + 12, ly + lh - 22,
           "SOURCES: WALL STREET JOURNAL, CNN, WASHINGTON POST - 6 DECEMBER 2026",
           2, GREY)
    # Middle row: Gambia, Cyprus, Fujian.
    row_y, row_h = 482, 230
    xs = (28, 354, 680)
    ws = (314, 314, 316)
    draw_card(c, xs[0], row_y, ws[0], row_h, "AFRICA",
              "GAMBIA COUNTS THE VOTES",
              "1.1M VOTERS CAST MARBLES ON SATURDAY. BARROW SEEKS A THIRD "
              "TERM. RESULTS DUE TONIGHT.",
              "REUTERS - 6 DEC 2026", scene_gambia)
    draw_card(c, xs[1], row_y, ws[1], row_h, "EUROPE",
              "CYPRUS VOTES TODAY",
              "227,642 VOTERS ELECT A 50 SEAT ASSEMBLY AND LOCAL COUNCILS. "
              "POLLS 08:00 TO 18:00.",
              "CNA (CYPRUS) - 6 DEC 2026", scene_cyprus)
    draw_card(c, xs[2], row_y, ws[2], row_h, "ASIA",
              "TUNNEL FIRE KILLS 26",
              "A TRUCK CAUGHT FIRE IN THE JIKENG TUNNEL. 26 PEOPLE DIED, "
              "MOST ON A BUS BEHIND IT.",
              "CCTV - 6 DEC 2026", scene_tunnel)
    # Bottom row: Waltz, F1, jobs.
    row_y = 724
    draw_card(c, xs[0], row_y, ws[0], row_h, "UNITED STATES",
              "TRUMP NAMES WALTZ",
              "UN AMBASSADOR WALTZ STARTS 1 JANUARY 2027. EX SECURITY "
              "ADVISER AFTER THE SIGNAL CHAT ROW.",
              "USA TODAY - 6 DEC 2026", scene_waltz)
    draw_card(c, xs[1], row_y, ws[1], row_h, "SPORT",
              "HADJAR ON POLE",
              "HADJAR TOOK A MAIDEN POLE, 1:23.956. ANTONELLI 0.117S BACK. "
              "THE FINALE IS TODAY.",
              "FIA - 6 DEC 2026", scene_f1)
    draw_card(c, xs[2], row_y, ws[2], row_h, "ECONOMY",
              "US JOBS STALL",
              "EMPLOYERS CUT 6,000 JOBS IN NOVEMBER. JOBLESS RATE 4.0 PER "
              "CENT. FED DECIDES 9 DECEMBER.",
              "WSJ - 6 DEC 2026", scene_jobs)
    # Footer.
    c.centred(512, 972, "ALL STORIES SOURCED AND DATED 6 DECEMBER 2026", 2, INK)
    return c


def main():
    out = os.environ.get("ENTRY_OUT", "/output/entry.png")
    page = build_page()
    data = page.png_bytes()
    parent = os.path.dirname(out)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(out, "wb") as f:
        f.write(data)


if __name__ == "__main__":
    main()
