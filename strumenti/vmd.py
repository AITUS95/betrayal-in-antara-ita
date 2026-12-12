"""Sierra VMD reader/writer (video in 8-bit palette, audio chunks copied verbatim)."""
import struct
HDR = 0x330

def lz_unpack(src, dest_len_hint=None):
    p = 0
    dataleft = struct.unpack_from('<I', src, 0)[0]; p = 4
    queue = bytearray(b'\x20' * 0x1000)
    if len(src) >= 8 and struct.unpack_from('<I', src, 4)[0] == 0x56781234:
        p = 8; qpos = 0x111; speclen = 0xF + 3
    else:
        qpos = 0xFEE; speclen = 100
    out = bytearray()
    while dataleft > 0 and p < len(src):
        tag = src[p]; p += 1
        if tag == 0xFF and dataleft > 8:
            for i in range(8):
                b = src[p]; p += 1; out.append(b); queue[qpos] = b; qpos = (qpos + 1) & 0xFFF
            dataleft -= 8
        else:
            for i in range(8):
                if dataleft == 0: break
                if tag & 1:
                    b = src[p]; p += 1; out.append(b); queue[qpos] = b; qpos = (qpos + 1) & 0xFFF
                    dataleft -= 1
                else:
                    chainofs = src[p] | ((src[p + 1] & 0xF0) << 4)
                    chainlen = (src[p + 1] & 0x0F) + 3; p += 2
                    if chainlen == speclen:
                        chainlen = src[p] + 0xF + 3; p += 1
                    for j in range(chainlen):
                        b = queue[(chainofs + j) & 0xFFF]; out.append(b); queue[qpos] = b; qpos = (qpos + 1) & 0xFFF
                    dataleft -= chainlen
                tag >>= 1
    return bytes(out)

def rle_unpack(src, p, count, dest):
    """returns (bytes written list, new p)"""
    used = 0
    if count & 1:
        dest.append(src[p]); p += 1; used += 1
    while used < count:
        l = src[p]; p += 1
        if l & 0x80:
            l = (l & 0x7F) * 2
            dest += src[p:p + l]; p += l
        else:
            a, b = src[p], src[p + 1]; p += 2
            dest += bytes([a, b]) * l
            l *= 2
        used += l
    return p

class VMD:
    def __init__(self, data):
        self.data = data
        h = data[:HDR]; self.header = bytearray(h)
        self.width, self.height = struct.unpack_from('<HH', h, 12)
        self.nblocks = struct.unpack_from('<H', h, 6)[0]
        self.fpb = struct.unpack_from('<H', h, 18)[0]
        self.toc = struct.unpack_from('<I', h, 812)[0]
        self.pal0 = [tuple(min(255, c * 4) for c in h[28 + i * 3:31 + i * 3]) for i in range(256)]
        raw = data[self.toc:self.toc + 6 * self.nblocks]
        recs = data[self.toc + 6 * self.nblocks:]
        self.blocks = []   # list of (raw6, [ (rec16, payload) ... ])
        for i in range(self.nblocks):
            r6 = raw[6 * i:6 * i + 6]
            off = struct.unpack_from('<I', r6, 2)[0]
            chunks = []
            for j in range(self.fpb):
                rec = recs[(i * self.fpb + j) * 16:(i * self.fpb + j + 1) * 16]
                size = struct.unpack_from('<I', rec, 2)[0]
                chunks.append((bytes(rec), data[off:off + size])); off += size
            self.blocks.append((bytes(r6), chunks))

    def decode(self):
        """yield (block_index, frame_indices(bytearray w*h), palette list) for every video chunk"""
        W, H = self.width, self.height
        cur = bytearray(W * H); pal = list(self.pal0)
        for bi, (r6, chunks) in enumerate(self.blocks):
            for rec, payload in chunks:
                if rec[0] != 2 or not payload: continue
                pal = self.apply(cur, rec, payload, pal)
                yield bi, bytes(cur), list(pal)

    def apply(self, cur, rec, payload, pal):
        W = self.width
        fx, fy, fx2, fy2 = struct.unpack_from('<HHHH', rec, 6)
        fw, fh = fx2 - fx + 1, fy2 - fy + 1
        p = 0; src = payload
        if rec[15] & 0x02:
            p += 2; pal = list(pal)
            for i in range(256):
                pal[i] = (min(255, src[p] * 4), min(255, src[p + 1] * 4), min(255, src[p + 2] * 4)); p += 3
        if p >= len(src): return pal
        meth = src[p]; p += 1
        if meth & 0x80:
            src = lz_unpack(src[p:]); p = 0; meth &= 0x7F
        prev = bytes(cur)
        for y in range(fh):
            row = (fy + y) * W + fx
            if meth == 2:
                cur[row:row + fw] = src[p:p + fw]; p += fw; continue
            ofs = 0
            while ofs < fw:
                ln = src[p]; p += 1
                if ln & 0x80:
                    ln = (ln & 0x7F) + 1
                    if meth == 3 and src[p] == 0xFF:
                        p += 1; tmp = bytearray(); p = rle_unpack(src, p, ln, tmp)
                        cur[row + ofs:row + ofs + ln] = tmp[:ln]
                    else:
                        cur[row + ofs:row + ofs + ln] = src[p:p + ln]; p += ln
                    ofs += ln
                else:
                    ofs += ln + 1      # copy from previous frame (already in cur)
        return pal

def encode_chunk(prev, new, W, H, rec, palette_bytes=None):
    """method-1 chunk turning prev into new; returns (rec16, payload) or None if identical and no palette"""
    diff = [i for i in range(W * H) if prev[i] != new[i]] if False else None
    rows = [y for y in range(H) if prev[y * W:(y + 1) * W] != new[y * W:(y + 1) * W]]
    out = bytearray(); rec = bytearray(rec)
    if palette_bytes is not None:
        out += palette_bytes; rec[15] |= 0x02
    else:
        rec[15] &= ~0x02 & 0xFF
    if not rows:
        # unchanged frame (or palette only): tiny 1x1 rect, meth 1 skip -- never emit an empty chunk: tiny 1x1 rect copying itself (meth 1 skip)
        struct.pack_into('<HHHH', rec, 6, 0, 0, 0, 0)
        out += bytes([1, 0])
        struct.pack_into('<I', rec, 2, len(out)); return bytes(rec), bytes(out)
    y0, y1 = rows[0], rows[-1]
    x0, x1 = W, -1
    for y in rows:
        a = prev[y * W:(y + 1) * W]; b = new[y * W:(y + 1) * W]
        xs = [x for x in range(W) if a[x] != b[x]]
        x0 = min(x0, xs[0]); x1 = max(x1, xs[-1])
    fw = x1 - x0 + 1
    out.append(1)
    for y in range(y0, y1 + 1):
        a = prev[y * W + x0:y * W + x1 + 1]; b = new[y * W + x0:y * W + x1 + 1]
        x = 0
        while x < fw:
            if a[x] == b[x]:
                n = 1
                while x + n < fw and n < 128 and a[x + n] == b[x + n]: n += 1
                out.append(n - 1); x += n
            else:
                n = 1
                while x + n < fw and n < 128 and not (a[x + n] == b[x + n] and (x + n + 1 >= fw or a[x + n + 1] == b[x + n + 1])): n += 1
                out.append(0x80 | (n - 1)); out += b[x:x + n]; x += n
    struct.pack_into('<HHHH', rec, 6, x0, y0, x1, y1)
    struct.pack_into('<I', rec, 2, len(out))
    return bytes(rec), bytes(out)

def write(vmd, blocks, path):
    """blocks: list of (raw6, [(rec16,payload)...]) — rewrites offsets and toc"""
    hdr = bytearray(vmd.header)
    data = bytearray(hdr)
    # keep any bytes between header and first block (unlikely) — data starts right after header
    first = struct.unpack_from('<I', blocks[0][0], 2)[0]
    data += vmd.data[HDR:first]
    raws = bytearray(); recs = bytearray()
    for r6, chunks in blocks:
        r6 = bytearray(r6); struct.pack_into('<I', r6, 2, len(data)); raws += r6
        for rec, payload in chunks:
            rec = bytearray(rec); struct.pack_into('<I', rec, 2, len(payload)); recs += rec; data += payload
    struct.pack_into('<I', data, 812, len(data))
    data += raws + recs
    open(path, 'wb').write(data)
