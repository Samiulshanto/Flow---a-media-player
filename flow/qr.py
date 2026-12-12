"""A tiny QR-code encoder (no dependencies): byte mode, error correction M, versions 1-6.

Enough for a link like http://192.168.1.20:8765/?t=<token> (up to 106 bytes). Used by the phone
remote so the app can show a code to scan without needing any extra package.
"""
from __future__ import annotations

# version -> (data codewords, EC codewords per block, blocks, alignment-pattern centres)
_V = {
    1: (16, 10, 1, []),
    2: (28, 16, 1, [6, 18]),
    3: (44, 26, 1, [6, 22]),
    4: (64, 18, 2, [6, 26]),
    5: (86, 24, 2, [6, 30]),
    6: (108, 16, 4, [6, 34]),
}
MAX_BYTES = 106


# ---- Reed-Solomon over GF(256) -------------------------------------------------------------
_EXP = [0] * 512
_LOG = [0] * 256
_x = 1
for _i in range(255):
    _EXP[_i] = _x
    _LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    _EXP[_i] = _EXP[_i - 255]


def _mul(a: int, b: int) -> int:
    return 0 if a == 0 or b == 0 else _EXP[_LOG[a] + _LOG[b]]


def _generator(n: int) -> list[int]:
    g = [1]
    for i in range(n):
        nxt = [0] * (len(g) + 1)
        for j, c in enumerate(g):
            nxt[j] ^= c
            nxt[j + 1] ^= _mul(c, _EXP[i])
        g = nxt
    return g


def _rs(data: list[int], n: int) -> list[int]:
    g = _generator(n)
    rem = [0] * n
    for b in data:
        f = b ^ rem[0]
        rem = rem[1:] + [0]
        if f:
            for i in range(n):
                rem[i] ^= _mul(g[i + 1], f)
    return rem


# ---- encoding ------------------------------------------------------------------------------
def _codewords(data: bytes, ver: int) -> list[int]:
    cap, ec_len, blocks, _ = _V[ver]
    bits: list[int] = []

    def put(val: int, n: int):
        for i in range(n - 1, -1, -1):
            bits.append((val >> i) & 1)

    put(0b0100, 4)
    put(len(data), 8)
    for b in data:
        put(b, 8)
    put(0, min(4, cap * 8 - len(bits)))
    while len(bits) % 8:
        bits.append(0)
    words = [int("".join(map(str, bits[i:i + 8])), 2) for i in range(0, len(bits), 8)]
    pad = (0xEC, 0x11)
    i = 0
    while len(words) < cap:
        words.append(pad[i % 2])
        i += 1
    per = cap // blocks
    parts = [words[k * per:(k + 1) * per] for k in range(blocks)]
    ecs = [_rs(p, ec_len) for p in parts]
    out = []
    for i in range(per):
        for p in parts:
            out.append(p[i])
    for i in range(ec_len):
        for e in ecs:
            out.append(e[i])
    return out


def _bch_format(mask: int) -> int:
    data = (0 << 3) | mask                      # error-correction level M = 00
    rem = data
    for _ in range(10):
        rem = (rem << 1) ^ ((rem >> 9) * 0x537)
    return ((data << 10) | rem) ^ 0x5412


def _masked(x: int, y: int, m: int) -> bool:
    return (
        (x + y) % 2 == 0, y % 2 == 0, x % 3 == 0, (x + y) % 3 == 0,
        (x // 3 + y // 2) % 2 == 0, x * y % 2 + x * y % 3 == 0,
        (x * y % 2 + x * y % 3) % 2 == 0, ((x + y) % 2 + x * y % 3) % 2 == 0,
    )[m]


def _penalty(m: list[list[bool]]) -> int:
    n = len(m)
    score = 0
    for grid in (m, [list(r) for r in zip(*m)]):          # rows, then columns
        for row in grid:
            run = 1
            for i in range(1, n):
                if row[i] == row[i - 1]:
                    run += 1
                else:
                    if run >= 5:
                        score += run - 2
                    run = 1
            if run >= 5:
                score += run - 2
            s = "".join("1" if v else "0" for v in row)
            score += 40 * (s.count("10111010000") + s.count("00001011101"))
    for y in range(n - 1):
        for x in range(n - 1):
            if m[y][x] == m[y][x + 1] == m[y + 1][x] == m[y + 1][x + 1]:
                score += 3
    dark = sum(v for row in m for v in row)
    score += 10 * (abs(dark * 20 - n * n * 10) // (n * n))
    return score


def make_matrix(text: str) -> list[list[bool]]:
    """Return the QR code as a square grid of booleans (True = dark module), without the quiet zone."""
    data = text.encode("utf-8")
    if len(data) > MAX_BYTES:
        raise ValueError("text too long for this QR encoder")
    ver = next(v for v in _V if len(data) <= {1: 14, 2: 26, 3: 42, 4: 62, 5: 84, 6: 106}[v])
    size = 17 + 4 * ver
    mod = [[False] * size for _ in range(size)]
    cur = [mod]                                             # the grid setf() draws on
    fn = [[False] * size for _ in range(size)]

    def setf(x, y, dark):
        if 0 <= x < size and 0 <= y < size:
            cur[0][y][x] = dark
            fn[y][x] = True

    for i in range(size):                                   # timing patterns
        setf(6, i, i % 2 == 0)
        setf(i, 6, i % 2 == 0)
    for cx, cy in ((3, 3), (size - 4, 3), (3, size - 4)):   # finders with separators
        for dy in range(-4, 5):
            for dx in range(-4, 5):
                d = max(abs(dx), abs(dy))
                setf(cx + dx, cy + dy, d not in (2, 4))
    pos = _V[ver][3]
    for i, py in enumerate(pos):                            # alignment patterns
        for j, px in enumerate(pos):
            if (i == 0 and j == 0) or (i == 0 and j == len(pos) - 1) or (i == len(pos) - 1 and j == 0):
                continue
            for dy in range(-2, 3):
                for dx in range(-2, 3):
                    setf(px + dx, py + dy, max(abs(dx), abs(dy)) != 1)

    def format_bits(mask):
        bits = _bch_format(mask)
        g = lambda i: (bits >> i) & 1 == 1
        for i in range(6):
            setf(8, i, g(i))
        setf(8, 7, g(6)); setf(8, 8, g(7)); setf(7, 8, g(8))
        for i in range(9, 15):
            setf(14 - i, 8, g(i))
        for i in range(8):
            setf(size - 1 - i, 8, g(i))
        for i in range(8, 15):
            setf(8, size - 15 + i, g(i))
        setf(8, size - 8, True)

    format_bits(0)                                          # reserve the format areas

    cw = _codewords(data, ver)
    bits = [(b >> (7 - k)) & 1 for b in cw for k in range(8)]
    i = 0
    right = size - 1
    while right >= 1:
        if right == 6:
            right = 5                                       # skip the vertical timing column
        for vert in range(size):
            for j in range(2):
                x = right - j
                y = size - 1 - vert if ((right + 1) & 2) == 0 else vert
                if not fn[y][x] and i < len(bits):
                    mod[y][x] = bits[i] == 1
                    i += 1
        right -= 2

    best, best_score = None, 10 ** 9
    for mask in range(8):
        cand = [row[:] for row in mod]
        for y in range(size):
            for x in range(size):
                if not fn[y][x] and _masked(x, y, mask):
                    cand[y][x] = not cand[y][x]
        cur[0] = cand                                       # let format_bits() draw onto the candidate
        format_bits(mask)
        cur[0] = mod
        sc = _penalty(cand)
        if sc < best_score:
            best, best_score = cand, sc
    return best
