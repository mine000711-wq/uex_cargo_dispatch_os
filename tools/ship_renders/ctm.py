"""Minimal OpenCTM reader (RAW / MG1 / MG2), positions + triangle indices only."""
import lzma
import struct

import numpy as np


class _R:
    def __init__(self, b):
        self.b, self.p = b, 0

    def take(self, n):
        v = self.b[self.p:self.p + n]
        if len(v) != n:
            raise ValueError("unexpected end of file")
        self.p += n
        return v

    def i32(self):
        return struct.unpack("<i", self.take(4))[0]

    def f32(self):
        return struct.unpack("<f", self.take(4))[0]

    def tag(self):
        return self.take(4)

    def string(self):
        return self.take(self.i32()).decode("utf-8", "replace")

    def expect(self, t):
        got = self.tag()
        if got != t:
            raise ValueError(f"expected {t!r}, got {got!r} at {self.p - 4}")


def _lzma_block(r, nbytes):
    packed = r.i32()
    props = r.take(5)
    data = r.take(packed)
    alone = props + struct.pack("<Q", nbytes) + data
    out = lzma.decompress(alone, format=lzma.FORMAT_ALONE)
    if len(out) != nbytes:
        raise ValueError("lzma size mismatch")
    return np.frombuffer(out, dtype=np.uint8)


def _unpack_ints(r, count, size, signed):
    raw = _lzma_block(r, count * size * 4).reshape(4, size, count)  # byte planes, MSB first
    v = (raw[0].astype(np.uint32) << 24) | (raw[1].astype(np.uint32) << 16) | \
        (raw[2].astype(np.uint32) << 8) | raw[3].astype(np.uint32)
    v = v.T.copy()  # (count, size)
    if signed:
        v = v.astype(np.int64)
        v = np.where(v & 1, -((v + 1) >> 1), v >> 1)
        return v
    return v.astype(np.int64)


def _unpack_floats(r, count, size):
    raw = _lzma_block(r, count * size * 4).reshape(4, size, count)
    u = (raw[0].astype(np.uint32) << 24) | (raw[1].astype(np.uint32) << 16) | \
        (raw[2].astype(np.uint32) << 8) | raw[3].astype(np.uint32)
    return u.T.copy().view(np.float32).reshape(count, size)


def _restore_indices(idx):
    # deltas are stored as uint32 and may wrap around (negative deltas)
    M = 0xFFFFFFFF
    a = idx[:, 0].tolist()
    b = idx[:, 1].tolist()
    c = idx[:, 2].tolist()
    for i in range(len(a)):
        if i >= 1:
            a[i] = (a[i] + a[i - 1]) & M
        c[i] = (c[i] + a[i]) & M
        if i >= 1 and a[i] == a[i - 1]:
            b[i] = (b[i] + b[i - 1]) & M
        else:
            b[i] = (b[i] + a[i]) & M
    return np.array([a, b, c], dtype=np.int64).T


def read_ctm(path):
    r = _R(open(path, "rb").read())
    r.expect(b"OCTM")
    version = r.i32()
    method = r.tag()
    nv, nt, nuv, nattr, flags = (r.i32() for _ in range(5))
    r.string()  # comment
    if version != 5:
        raise ValueError(f"unsupported version {version}")

    if method == b"RAW\0":
        r.expect(b"INDX")
        idx = np.frombuffer(r.take(nt * 12), dtype="<u4").reshape(nt, 3)
        r.expect(b"VERT")
        verts = np.frombuffer(r.take(nv * 12), dtype="<f4").reshape(nv, 3)
    elif method == b"MG1\0":
        r.expect(b"INDX")
        idx = _restore_indices(_unpack_ints(r, nt, 3, False))
        r.expect(b"VERT")
        verts = _unpack_floats(r, nv, 3)
    elif method == b"MG2\0":
        r.expect(b"MG2H")
        prec = r.f32()
        r.f32()  # normal precision
        mn = np.array([r.f32() for _ in range(3)])
        mx = np.array([r.f32() for _ in range(3)])
        div = np.array([r.i32() for _ in range(3)])
        r.expect(b"VERT")
        iv = _unpack_ints(r, nv, 3, False)
        r.expect(b"GIDX")
        grid = np.cumsum(_unpack_ints(r, nv, 1, False)[:, 0])
        r.expect(b"INDX")
        idx = _restore_indices(_unpack_ints(r, nt, 3, False))

        size = (mx - mn) / div
        ydiv, zdiv = div[0], div[0] * div[1]
        gz = grid // zdiv
        rem = grid - gz * zdiv
        gy = rem // ydiv
        gx = rem - gy * ydiv
        origin = mn + np.stack([gx, gy, gz], axis=1) * size
        dx = iv[:, 0].copy()
        for i in range(1, nv):
            if grid[i] == grid[i - 1]:
                dx[i] += dx[i - 1]
        verts = np.empty((nv, 3))
        verts[:, 0] = prec * dx + origin[:, 0]
        verts[:, 1] = prec * iv[:, 1] + origin[:, 1]
        verts[:, 2] = prec * iv[:, 2] + origin[:, 2]
    else:
        raise ValueError(f"unknown method {method!r}")

    idx = np.asarray(idx, dtype=np.int64)
    if idx.size and (idx.min() < 0 or idx.max() >= nv):
        raise ValueError("triangle index out of range")
    return np.asarray(verts, dtype=np.float64), idx


if __name__ == "__main__":
    import sys
    for p in sys.argv[1:]:
        v, t = read_ctm(p)
        ext = v.max(0) - v.min(0)
        print(f"{p}: verts={len(v)} tris={len(t)} extent={np.round(ext, 2)} min={np.round(v.min(0), 2)}")
