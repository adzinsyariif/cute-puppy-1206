#!/usr/bin/env python3
"""Draw the Cutest Puppy: draws one cute puppy image with code.

Pure Python standard library (the sandbox image is python:3.13-slim, no PIL):
a scanline RGB rasterizer plus a hand-written PNG encoder. Deterministic, no
network, reads no files. Writes the image to /output/entry.png (the output
directory can be overridden with MAKEFUN_OUTPUT_DIR for local runs).
"""

import binascii
import math
import os
import struct
import sys
import zlib

W = 1024
H = 1024

# --------------------------------------------------------------------------
# Palette
# --------------------------------------------------------------------------

BG_TOP = (255, 244, 227)
BG_BOT = (255, 226, 210)
HALO = (216, 242, 226)
HALO_RING = (178, 226, 199)
DOT = (255, 255, 255)
CREAM = (255, 247, 232)
CREAM_SHADE = (250, 231, 199)
MUZZLE = (255, 253, 247)
CARAMEL = (201, 138, 94)
CARAMEL_DARK = (176, 118, 74)
INNER_EAR = (244, 194, 178)
EYE = (66, 44, 34)
EYE_IRIS = (122, 79, 52)
NOSE = (140, 84, 78)
MOUTH = (120, 78, 62)
BLUSH = (255, 168, 176)
COLLAR = (255, 122, 133)
GOLD = (255, 196, 64)
BOW = (148, 222, 196)
WING = (196, 181, 255)
WING_DARK = (150, 128, 235)
SHADOW = (214, 170, 150)

# --------------------------------------------------------------------------
# Rasterizer
# --------------------------------------------------------------------------


class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)

    def _span(self, y, x0, x1, color):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        off = (y * self.w + x0) * 3
        n = x1 - x0 + 1
        self.px[off:off + n * 3] = bytes(color) * n

    def _span_blend(self, y, x0, x1, color, alpha):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        a = alpha / 255.0
        ia = 1.0 - a
        r, g, b = color
        base = (y * self.w) * 3
        for x in range(x0, x1 + 1):
            o = base + x * 3
            self.px[o] = int(self.px[o] * ia + r * a)
            self.px[o + 1] = int(self.px[o + 1] * ia + g * a)
            self.px[o + 2] = int(self.px[o + 2] * ia + b * a)

    def fill_rect(self, x0, y0, x1, y1, color):
        for y in range(int(y0), int(y1) + 1):
            self._span(y, int(x0), int(x1), color)

    def fill_ellipse(self, cx, cy, rx, ry, color, alpha=255):
        cx, cy, rx, ry = float(cx), float(cy), float(rx), float(ry)
        y0 = int(math.ceil(cy - ry))
        y1 = int(math.floor(cy + ry))
        for y in range(y0, y1 + 1):
            t = (y - cy) / ry
            if abs(t) > 1.0:
                continue
            dx = rx * math.sqrt(1.0 - t * t)
            if alpha >= 255:
                self._span(y, int(math.ceil(cx - dx)), int(math.floor(cx + dx)), color)
            else:
                self._span_blend(y, int(math.ceil(cx - dx)), int(math.floor(cx + dx)), color, alpha)

    def fill_circle(self, cx, cy, r, color, alpha=255):
        self.fill_ellipse(cx, cy, r, r, color, alpha)

    def fill_polygon(self, points, color):
        ys = [p[1] for p in points]
        y0 = int(math.ceil(min(ys)))
        y1 = int(math.floor(max(ys)))
        n = len(points)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x_a, y_a = points[i]
                x_b, y_b = points[(i + 1) % n]
                if y_a == y_b:
                    continue
                if (y_a <= y < y_b) or (y_b <= y < y_a):
                    xs.append(x_a + (y - y_a) * (x_b - x_a) / (y_b - y_a))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(y, int(math.ceil(xs[i])), int(math.floor(xs[i + 1])), color)

    def thick_line(self, x0, y0, x1, y1, width, color):
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(dist / max(1.0, width * 0.4)))
        r = width / 2.0
        for i in range(steps + 1):
            t = i / steps
            self.fill_circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, color)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color):
        steps = max(8, int(abs(a1 - a0) * max(rx, ry) / max(1.0, width * 0.4)))
        r = width / 2.0
        for i in range(steps + 1):
            t = a0 + (a1 - a0) * (i / steps)
            self.fill_circle(cx + rx * math.cos(t), cy + ry * math.sin(t), r, color)

    def heart(self, cx, cy, s, color):
        self.fill_circle(cx - 0.38 * s, cy - 0.25 * s, 0.42 * s, color)
        self.fill_circle(cx + 0.38 * s, cy - 0.25 * s, 0.42 * s, color)
        self.fill_polygon(
            [(cx - 0.78 * s, cy - 0.05 * s), (cx + 0.78 * s, cy - 0.05 * s), (cx, cy + 0.95 * s)],
            color,
        )

    def sparkle(self, cx, cy, s, color):
        self.fill_polygon([(cx, cy - s), (cx + 0.18 * s, cy), (cx, cy + s), (cx - 0.18 * s, cy)], color)
        self.fill_polygon([(cx - s, cy), (cx, cy + 0.18 * s), (cx + s, cy), (cx, cy - 0.18 * s)], color)


def lerp_color(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# --------------------------------------------------------------------------
# The puppy (v3: final polish — butterfly on the nose, tongue, fur detail)
# --------------------------------------------------------------------------


def draw():
    c = Canvas(W, H)

    # Background gradient
    for y in range(H):
        c._span(y, 0, W - 1, lerp_color(BG_TOP, BG_BOT, y / (H - 1)))

    # Halo circle behind the puppy
    c.fill_circle(512, 500, 368, HALO_RING)
    c.fill_circle(512, 500, 352, HALO)

    # Polka dots (deterministic scatter, kept off the puppy's face)
    dots = [
        (120, 150, 14), (240, 90, 10), (880, 120, 13), (790, 210, 9),
        (90, 420, 11), (930, 400, 12), (150, 700, 10), (890, 680, 11),
        (330, 120, 8), (690, 90, 9), (60, 860, 12), (960, 850, 10),
        (430, 70, 8), (600, 130, 7), (210, 300, 8), (820, 520, 8),
    ]
    for dx, dy, dr in dots:
        c.fill_circle(dx, dy, dr, DOT, alpha=150)

    # Ground shadow
    c.fill_ellipse(512, 872, 305, 46, SHADOW, alpha=110)

    # Tail (fluffy curl peeking out on the right)
    c.arc(738, 796, 58, 50, -0.35 * math.pi, 1.1 * math.pi, 44, CREAM)
    c.arc(738, 796, 58, 50, -0.35 * math.pi, 1.1 * math.pi, 44, CREAM_SHADE)
    c.arc(738, 796, 58, 50, -0.1 * math.pi, 0.9 * math.pi, 30, CREAM)
    c.fill_circle(794, 764, 22, CREAM)

    # Body (sitting, chubby) + soft belly
    c.fill_ellipse(512, 732, 218, 178, CREAM)
    c.fill_ellipse(512, 768, 148, 118, MUZZLE)

    # Hind paws with pink toe beans
    for px in (320, 704):
        c.fill_ellipse(px, 854, 80, 50, CREAM)
        c.fill_ellipse(px, 862, 30, 18, INNER_EAR)
        for tx in (-36, 0, 36):
            c.fill_circle(px + tx, 838, 9, INNER_EAR)

    # Front legs + paws (soft shade behind each leg for separation)
    c.fill_ellipse(448, 806, 52, 102, CREAM_SHADE, alpha=120)
    c.fill_ellipse(576, 806, 52, 102, CREAM_SHADE, alpha=120)
    c.fill_ellipse(448, 802, 44, 98, CREAM)
    c.fill_ellipse(576, 802, 44, 98, CREAM)
    for px in (448, 576):
        c.fill_ellipse(px, 890, 54, 31, CREAM)
        c.thick_line(px - 18, 876, px - 18, 892, 5, CREAM_SHADE)
        c.thick_line(px + 18, 876, px + 18, 892, 5, CREAM_SHADE)

    # Ears (floppy, behind head): wide caramel with a darker tip + inner ear
    for ex in (292, 732):
        c.fill_ellipse(ex, 478, 82, 172, CARAMEL)
        c.fill_ellipse(ex, 610, 66, 52, CARAMEL_DARK)
        c.fill_ellipse(ex, 492, 44, 122, INNER_EAR)

    # Neck shadow under the head
    c.fill_ellipse(512, 656, 170, 42, CREAM_SHADE, alpha=160)

    # Head (oversized, round) + cheek fluff
    c.fill_circle(512, 438, 240, CREAM)
    c.fill_circle(316, 540, 62, CREAM)
    c.fill_circle(708, 540, 62, CREAM)

    # Caramel eye patch over the left eye
    c.fill_ellipse(402, 418, 98, 108, CARAMEL)

    # Forehead tuft
    c.fill_ellipse(478, 206, 34, 26, CREAM)
    c.fill_ellipse(518, 196, 38, 30, CREAM)
    c.fill_ellipse(556, 208, 32, 24, CREAM)

    # Muzzle
    c.fill_ellipse(512, 550, 114, 80, MUZZLE)

    # Nose + highlight, tiny mouth, little tongue, muzzle freckles
    c.fill_ellipse(512, 514, 35, 25, NOSE)
    c.fill_ellipse(500, 505, 11, 7, (196, 138, 130))
    c.arc(488, 542, 24, 18, 0.15 * math.pi, 0.85 * math.pi, 7, MOUTH)
    c.arc(536, 542, 24, 18, 0.15 * math.pi, 0.85 * math.pi, 7, MOUTH)
    c.fill_ellipse(512, 574, 16, 20, (255, 150, 165))
    c.thick_line(512, 560, 512, 586, 4, (240, 120, 140))
    for fx, fy in ((452, 528), (466, 540), (558, 540), (572, 528)):
        c.fill_circle(fx, fy, 4, CREAM_SHADE)

    # Eyes: iris ring, glossy double highlight, lid line, brow
    for ex in (404, 620):
        c.fill_ellipse(ex, 432, 46, 58, EYE)
        c.fill_ellipse(ex, 440, 34, 44, EYE_IRIS)
        c.fill_ellipse(ex, 434, 27, 36, EYE)
        c.fill_circle(ex - 13, 410, 13, (255, 255, 255))
        c.fill_circle(ex + 11, 450, 6, (255, 255, 255))
        c.arc(ex, 428, 48, 58, 1.12 * math.pi, 1.88 * math.pi, 8, EYE)
        c.arc(ex, 352, 34, 16, 1.15 * math.pi, 1.85 * math.pi, 7, CARAMEL_DARK)

    # Blush
    c.fill_ellipse(344, 540, 58, 33, BLUSH, alpha=140)
    c.fill_ellipse(680, 540, 58, 33, BLUSH, alpha=140)

    # Collar with gold heart tag
    c.fill_ellipse(512, 668, 168, 40, COLLAR)
    c.fill_ellipse(512, 652, 168, 40, CREAM)
    c.fill_ellipse(512, 676, 168, 40, COLLAR)
    c.fill_ellipse(512, 660, 168, 40, CREAM)
    c.heart(512, 700, 30, GOLD)
    c.fill_circle(512, 674, 7, (214, 150, 30))

    # Mint bow on the right ear
    c.fill_polygon([(700, 300), (648, 272), (650, 330)], BOW)
    c.fill_polygon([(700, 300), (752, 272), (750, 330)], BOW)
    c.fill_circle(700, 300, 14, (110, 200, 170))

    # Butterfly that just landed on the puppy's nose
    c.fill_ellipse(486, 478, 20, 13, WING)
    c.fill_ellipse(538, 478, 20, 13, WING)
    c.fill_ellipse(492, 496, 13, 9, WING_DARK)
    c.fill_ellipse(532, 496, 13, 9, WING_DARK)
    c.thick_line(512, 468, 512, 502, 6, (90, 70, 130))
    c.arc(503, 460, 9, 7, 0.9 * math.pi, 1.7 * math.pi, 3, (90, 70, 130))
    c.arc(521, 460, 9, 7, 1.3 * math.pi, 2.1 * math.pi, 3, (90, 70, 130))

    # Sparkles + floating hearts
    c.sparkle(212, 240, 22, GOLD)
    c.sparkle(816, 300, 18, GOLD)
    c.sparkle(806, 648, 14, GOLD)
    c.heart(168, 560, 20, BLUSH)
    c.heart(856, 470, 16, BLUSH)

    return c


# --------------------------------------------------------------------------
# PNG encoder (zlib + struct, filter 0 per row)
# --------------------------------------------------------------------------


def encode_png(canvas):
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)
        raw.extend(canvas.px[y * stride:(y + 1) * stride])
    compressed = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", binascii.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", compressed)
        + chunk(b"IEND", b"")
    )


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    png = encode_png(draw())
    with open(os.path.join(out_dir, "entry.png"), "wb") as f:
        f.write(png)
    return 0


if __name__ == "__main__":
    sys.exit(main())
