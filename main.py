import os, math, zlib, struct

W = H = 1024
SS = 2
BW, BH = W * SS, H * SS
px = bytearray(BW * BH * 3)

NAVY = (10, 22, 48)
DEEP = (8, 17, 38)
CREAM = (246, 235, 206)
ORANGE = (240, 121, 38)
TEAL = (52, 210, 198)
GOLD = (250, 197, 96)


def blend(x, y, c, a=1.0):
    if x < 0 or y < 0 or x >= W or y >= H:
        return
    if a > 1.0:
        a = 1.0
    if a < 0.0:
        a = 0.0
    for sy in range(SS):
        for sx in range(SS):
            i = (((y * SS + sy) * BW) + x * SS + sx) * 3
            px[i] = int(px[i] + (c[0] - px[i]) * a)
            px[i + 1] = int(px[i + 1] + (c[1] - px[i + 1]) * a)
            px[i + 2] = int(px[i + 2] + (c[2] - px[i + 2]) * a)


def _span(y, xa, xb, b):
    if xa < 0:
        xa = 0
    if xb >= BW:
        xb = BW - 1
    if xb < xa:
        return
    i = (y * BW + xa) * 3
    px[i:i + (xb - xa + 1) * 3] = b * (xb - xa + 1)


def rect(x0, y0, x1, y1, c):
    b = bytes(c)
    bx0 = max(0, int(x0 * SS))
    bx1 = min(BW, int(x1 * SS)) - 1
    by0 = max(0, int(y0 * SS))
    by1 = min(BH, int(y1 * SS)) - 1
    for y in range(by0, by1 + 1):
        _span(y, bx0, bx1, b)


def ellipse(cx, cy, rx, ry, c):
    b = bytes(c)
    cxb, cyb, rxb, ryb = cx * SS, cy * SS, rx * SS, ry * SS
    y0 = max(0, int(math.ceil(cyb - ryb - 0.5)))
    y1 = min(BH - 1, int(math.floor(cyb + ryb - 0.5)))
    for y in range(y0, y1 + 1):
        v = (y + 0.5 - cyb) / ryb
        q = 1.0 - v * v
        if q < 0:
            continue
        hw = rxb * math.sqrt(q)
        xa = int(math.ceil(cxb - hw - 0.5))
        xb = int(math.floor(cxb + hw - 0.5))
        _span(y, xa, xb, b)


def polygon(points, c):
    b = bytes(c)
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    y0 = max(0, int(math.floor(min(ys) - 0.5)))
    y1 = min(BH - 1, int(math.ceil(max(ys) + 0.5)))
    n = len(pts)
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            ax, ay = pts[i]
            bx_, by_ = pts[(i + 1) % n]
            if (ay <= yc < by_) or (by_ <= yc < ay):
                xs.append(ax + (yc - ay) * (bx_ - ax) / (by_ - ay))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            xa = int(math.ceil(xs[k] - 0.5))
            xb = int(math.floor(xs[k + 1] - 0.5))
            _span(y, xa, xb, b)


def thick(x0, y0, x1, y1, w, c):
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    r = w / 2.0
    if L < 1e-9:
        ellipse(x0, y0, r, r, c)
        return
    nx, ny = -dy / L * r, dx / L * r
    polygon([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
             (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], c)
    ellipse(x0, y0, r, r, c)
    ellipse(x1, y1, r, r, c)


def ring(cx, cy, r, t, c):
    b = bytes(c)
    cxb, cyb, rob, rib = cx * SS, cy * SS, r * SS, (r - t) * SS
    y0 = max(0, int(math.floor(cyb - rob - 0.5)))
    y1 = min(BH - 1, int(math.ceil(cyb + rob - 0.5)))
    for y in range(y0, y1 + 1):
        dy = y + 0.5 - cyb
        if abs(dy) >= rob:
            continue
        ho = math.sqrt(rob * rob - dy * dy)
        if abs(dy) < rib:
            hi = math.sqrt(rib * rib - dy * dy)
            spans = ((cxb - ho, cxb - hi), (cxb + hi, cxb + ho))
        else:
            spans = ((cxb - ho, cxb + ho),)
        for a, bb in spans:
            _span(y, int(math.ceil(a - 0.5)), int(math.floor(bb - 0.5)), b)


def arc(cx, cy, r, a0, a1, w, c):
    steps = max(2, int(abs(a1 - a0) / 3.0))
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + r * math.cos(a), cy + r * math.sin(a))
        if prev is not None:
            thick(prev[0], prev[1], p[0], p[1], w, c)
        prev = p


def draw_patch():
    cx = cy = 512
    ellipse(cx, cy, 488, 488, CREAM)
    ellipse(cx, cy, 476, 476, NAVY)
    for k in range(56):
        a0 = k * 360.0 / 56 + 1.5
        a1 = (k + 1) * 360.0 / 56 - 1.5
        arc(cx, cy, 466, a0, a1, 9, CREAM)
    ellipse(cx, cy, 456, 456, ORANGE)
    ellipse(cx, cy, 430, 430, CREAM)
    ellipse(cx, cy, 422, 422, TEAL)
    ellipse(cx, cy, 414, 414, DEEP)


def draw_radar():
    for r in (250, 292, 334, 376):
        arc(512, 960, r, 200, 340, 6, (22, 62, 92))
    ellipse(238, 768, 5, 5, TEAL)
    ellipse(820, 744, 5, 5, TEAL)
    ellipse(694, 618, 4, 4, GOLD)


def draw_orbit():
    cx, cy, rx, ry, th = 512, 408, 302, 108, -0.314
    ct, st = math.cos(th), math.sin(th)
    prev = None
    for i in range(121):
        t = 2 * math.pi * i / 120
        x = cx + rx * math.cos(t) * ct - ry * math.sin(t) * st
        y = cy + rx * math.cos(t) * st + ry * math.sin(t) * ct
        if prev is not None:
            thick(prev[0], prev[1], x, y, 7, TEAL)
        prev = (x, y)
    sx, sy = 739, 275
    polygon([(708, 270), (726, 264), (730, 280), (712, 286)], ORANGE)
    polygon([(752, 264), (770, 270), (766, 286), (748, 280)], ORANGE)
    thick(712, 275, 766, 275, 4, CREAM)
    ellipse(sx, sy, 12, 12, CREAM)
    ellipse(sx, sy, 5, 5, TEAL)
    thick(sx, sy, sx, sy - 22, 4, CREAM)
    ellipse(sx, sy - 25, 6, 6, TEAL)


def draw_emblem():
    ellipse(512, 396, 208, 208, ORANGE)
    ring(512, 396, 196, 5, CREAM)
    # crescent moon
    ellipse(286, 250, 52, 52, CREAM)
    ellipse(304, 241, 45, 45, DEEP)
    # shoulders
    polygon([(372, 602), (652, 602), (610, 512), (414, 512)], CREAM)
    rect(388, 574, 636, 592, ORANGE)
    # neck
    rect(478, 478, 546, 524, DEEP)
    # head silhouette (cream rim, dark inner)
    ellipse(512, 360, 100, 94, CREAM)
    rect(412, 360, 612, 472, CREAM)
    ellipse(512, 472, 100, 54, CREAM)
    ellipse(512, 360, 92, 86, DEEP)
    rect(420, 360, 604, 472, DEEP)
    ellipse(512, 472, 92, 46, DEEP)
    # collar notch over chin
    polygon([(456, 512), (568, 512), (556, 548), (468, 548)], DEEP)
    # ear pods
    ellipse(408, 404, 20, 20, CREAM)
    ellipse(408, 404, 9, 9, ORANGE)
    ellipse(616, 404, 20, 20, CREAM)
    ellipse(616, 404, 9, 9, ORANGE)
    # antenna
    thick(512, 278, 512, 230, 9, CREAM)
    ellipse(512, 224, 14, 14, TEAL)
    ellipse(512, 224, 5, 5, CREAM)
    # visor
    rect(466, 354, 558, 430, CREAM)
    ellipse(466, 392, 38, 38, CREAM)
    ellipse(558, 392, 38, 38, CREAM)
    rect(474, 364, 550, 420, DEEP)
    ellipse(474, 392, 28, 28, DEEP)
    ellipse(550, 392, 28, 28, DEEP)
    # glowing eyes
    ellipse(484, 392, 22, 15, (18, 62, 78))
    ellipse(540, 392, 22, 15, (18, 62, 78))
    ellipse(484, 392, 16, 10, TEAL)
    ellipse(540, 392, 16, 10, TEAL)
    ellipse(479, 389, 4, 3, (200, 255, 245))
    ellipse(535, 389, 4, 3, (200, 255, 245))
    # mouth grille
    for yy in (446, 458, 470):
        rect(486, yy, 538, yy + 6, CREAM)
    star4(512, 532, 10, TEAL)
    ellipse(512, 532, 4, 4, CREAM)


def star4(x, y, r, c):
    k = r * 0.24
    polygon([(x, y - r), (x + k, y - k), (x + r, y), (x + k, y + k),
             (x, y + r), (x - k, y + k), (x - r, y), (x - k, y - k)], c)


def draw_stars():
    big = [(276, 346, 15, CREAM), (734, 196, 15, CREAM),
           (770, 470, 14, GOLD), (264, 578, 13, CREAM),
           (752, 600, 13, GOLD), (512, 150, 12, GOLD)]
    med = [(392, 196, 9, TEAL), (648, 210, 9, GOLD),
           (196, 430, 9, CREAM), (812, 300, 9, CREAM)]
    dots = [(238, 214, 4, TEAL), (432, 166, 3, CREAM),
            (592, 150, 3, CREAM), (686, 300, 4, CREAM),
            (240, 430, 3, GOLD), (150, 560, 4, TEAL),
            (840, 560, 4, CREAM), (214, 600, 3, GOLD),
            (800, 640, 4, TEAL), (858, 700, 4, GOLD),
            (166, 668, 4, CREAM), (866, 780, 3, TEAL),
            (470, 630, 3, GOLD), (560, 636, 3, CREAM)]
    for x, y, r, c in big + med:
        star4(x, y, r, c)
    for x, y, r, c in dots:
        ellipse(x, y, r, r, c)


FONT = {
    "N": ("10001", "11001", "10101", "10101", "10011", "10001", "10001"),
    "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01110"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    ".": ("00000", "00000", "00000", "00000", "00000", "00110", "00110"),
    ":": ("00000", "00110", "00110", "00000", "00110", "00110", "00000"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}


def draw_text(txt, cx, y, sc, col, gap=1, shadow=None, off=(6, 7)):
    pitch = (5 + gap) * sc
    width = len(txt) * 5 * sc + (len(txt) - 1) * gap * sc
    x0 = int(round(cx - width / 2.0))
    layers = []
    if shadow is not None:
        layers.append((shadow, off[0], off[1]))
    layers.append((col, 0, 0))
    for colour, ox, oy in layers:
        for i, ch in enumerate(txt):
            gx = x0 + i * pitch + ox
            g = FONT[ch]
            for r in range(7):
                c = 0
                row = g[r]
                while c < 5:
                    if row[c] == "1":
                        c2 = c + 1
                        while c2 < 5 and row[c2] == "1":
                            c2 += 1
                        rect(gx + c * sc, y + oy + r * sc,
                             gx + c2 * sc, y + oy + (r + 1) * sc, colour)
                        c = c2
                    else:
                        c += 1


def write_png(path):
    out = bytearray(W * H * 3)
    for y in range(H):
        b0 = y * 2 * BW * 3
        b1 = b0 + BW * 3
        o = y * W * 3
        for x in range(W):
            i = b0 + x * 6
            j = b1 + x * 6
            k = o + x * 3
            out[k] = (px[i] + px[i + 3] + px[j] + px[j + 3]) >> 2
            out[k + 1] = (px[i + 1] + px[i + 4] + px[j + 1] + px[j + 4]) >> 2
            out[k + 2] = (px[i + 2] + px[i + 5] + px[j + 2] + px[j + 5]) >> 2
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += out[y * W * 3:(y + 1) * W * 3]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", comp) + chunk(b"IEND", b""))
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)


def main():
    rect(0, 0, W, H, NAVY)
    draw_patch()
    draw_radar()
    draw_stars()
    draw_orbit()
    draw_emblem()
    draw_text("NIGHT SHIFT", 512, 668, 10, CREAM, 1, ORANGE, (6, 7))
    draw_text("OPERATOR", 512, 768, 9, TEAL, 2, (214, 100, 36), (5, 6))
    draw_text("EST. 03:00", 512, 856, 5, GOLD, 1, ORANGE, (3, 3))
    star4(318, 873, 11, CREAM)
    star4(706, 873, 11, CREAM)
    ellipse(318, 873, 4, 4, TEAL)
    ellipse(706, 873, 4, 4, TEAL)
    out = os.path.join(os.environ.get("OUTPUT_DIR", "/output"), "entry.png")
    write_png(out)


if __name__ == "__main__":
    main()
