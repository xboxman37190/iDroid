#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""What iDroid needs to know of another build of the iPhone Duo's iOS, from Apple's IPSW of it.

  port-duo.py fetch URL DIR     the members install reads, by HTTP ranges; prints their sizes
  port-duo.py literals OLD NEW  the clock literals of kernel/loader.cpp (set_counter_rate) in the
                                cache in NEW, by those known in the cache in OLD
Prints names, sizes, addresses and versions only: nothing of the firmware itself.
"""
import bisect, json, os, plistlib, struct, subprocess, sys, urllib.request, zlib

BOARD = os.environ.get("BOARD", "v68ap")
# kernel/loader.cpp's for 24B91034: seconds a tick, then ticks a second.
KNOWN = ([0x19EBBDFC0, 0x1B1DBCC40, 0x1BFD8E548, 0x205AC1410, 0x20C5CA300, 0x2249F66D8, 0x22A348368,
          0x22A6CE2C8, 0x22A7A4540, 0x249DD75E0, 0x26793B8A0, 0x2C484B720],
         [0x19EBBDBC0, 0x1B1DBCAF0, 0x1BFD8E550, 0x205AC2070, 0x205C530C8, 0x20C5CA350, 0x2249F6218,
          0x22A3481A8, 0x22A6CE568, 0x2BE8594C8])


def ranged(url, a, b):
    r = urllib.request.Request(url, headers={"Range": f"bytes={a}-{b}"})
    with urllib.request.urlopen(r, timeout=120) as f:
        assert f.status == 206
        return f.read()


def directory(url):
    with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=60) as f:
        size = int(f.headers["Content-Length"])
    tail = ranged(url, size - 65536, size - 1)
    e = tail.rfind(b"PK\x05\x06")
    n, off = struct.unpack_from("<II", tail, e + 12)
    if off == 0xFFFFFFFF or n == 0xFFFFFFFF:
        z = struct.unpack_from("<Q", tail, e - 20 + 8)[0]
        n, off = struct.unpack_from("<QQ", ranged(url, z, z + 55), 40)
    cd, out, p = ranged(url, off, off + n - 1), {}, 0
    while cd[p:p + 4] == b"PK\x01\x02":
        method = struct.unpack_from("<H", cd, p + 10)[0]
        crc, c, u = struct.unpack_from("<III", cd, p + 16)
        nl, el, cl = struct.unpack_from("<HHH", cd, p + 28)
        h = struct.unpack_from("<I", cd, p + 42)[0]
        name, q = cd[p + 46:p + 46 + nl].decode(), p + 46 + nl
        while q < p + 46 + nl + el:
            i, s = struct.unpack_from("<HH", cd, q)
            if i == 1:
                v = q + 4
                if u == 0xFFFFFFFF: u = struct.unpack_from("<Q", cd, v)[0]; v += 8
                if c == 0xFFFFFFFF: c = struct.unpack_from("<Q", cd, v)[0]; v += 8
                if h == 0xFFFFFFFF: h = struct.unpack_from("<Q", cd, v)[0]
            q += 4 + s
        out[name] = (method, crc, c, u, h)
        p += 46 + nl + el + cl
    return size, out


def data_at(url, m):
    lh = ranged(url, m[4], m[4] + 29)
    a, b = struct.unpack_from("<HH", lh, 26)
    return m[4] + 30 + a + b


def member(url, m):
    at = data_at(url, m)
    b = ranged(url, at, at + m[2] - 1)
    return zlib.decompress(b, -15) if m[0] == 8 else b


def fetch(url, d):
    os.makedirs(d, exist_ok=True)
    size, zd = directory(url)
    man = plistlib.loads(member(url, zd["BuildManifest.plist"]))
    ident = next(b for b in man["BuildIdentities"] if b["Info"]["DeviceClass"].lower() == BOARD
                 and "Erase" in b["Info"].get("Variant", "Erase"))["Manifest"]
    path = lambda k: ident[k]["Info"]["Path"]
    print("components:", " ".join(sorted(k for k in ident if "Cryptex" in k or k in ("OS", "DeviceTree", "KernelCache"))))
    info = {"url": url, "ipswSize": size, "version": man["ProductVersion"], "build": man["ProductBuildVersion"]}
    for key, comp in (("tree", "DeviceTree"), ("cryptex", "Cryptex1,SystemOS"), ("system", "OS"), ("app", "Cryptex1,AppOS")):
        if comp not in ident: continue
        name = path(comp); m = zd[name]
        info[key] = {"name": name, "method": m[0], "packed": m[2], "size": m[3]}
        out = os.path.join(d, os.path.basename(name))
        if os.path.exists(out): continue
        if m[2] < 64 << 20:
            open(out, "wb").write(member(url, m))
        else:
            assert m[0] == 0, name
            at = data_at(url, m)
            subprocess.run(["curl", "-fsS", "--retry", "5", "-r", f"{at}-{at + m[2] - 1}", "-o", out, url], check=True)
            assert os.path.getsize(out) == m[3], name
    k = member(url, zd[path("KernelCache")])
    try:
        import pyimg4
        p = pyimg4.IM4P(k).payload; p.decompress(); k = p.output().data
        a = k.find(b"Darwin Kernel Version"); info["kern"] = k[a:k.index(b"\0", a)].decode()
    except Exception as e:
        info["kern"] = ""; print("no kernel version:", type(e).__name__, e)
    json.dump(info, open(os.path.join(d, "info.json"), "w"), indent=1)
    print(json.dumps(info, indent=1))


class Cache:
    def __init__(self, d):
        self.maps = []
        names = sorted(n for n in os.listdir(d) if n.startswith("dyld_shared_cache_arm64e") and
                       not n.endswith((".atlas", ".symbols", ".map", ".idroid-islands")))
        for n in names:
            f = open(os.path.join(d, n), "rb"); h = f.read(0x400)
            if h[:6] != b"dyld_v": continue
            o, c = struct.unpack_from("<II", h, 0x10)
            f.seek(o); t = f.read(32 * c)
            for i in range(c):
                a, s, off, _, _ = struct.unpack_from("<QQQII", t, 32 * i)
                self.maps.append((a, s, off, f))
            if "." not in n:
                self.uuid = h[0x58:0x68].hex(); self.main = f
                io, ic = struct.unpack_from("<II", h, 0x1C0)
                f.seek(io); t = f.read(32 * ic); self.images = {}
                for i in range(ic):
                    a, _, _, po, _ = struct.unpack_from("<QQQII", t, 32 * i)
                    f.seek(po); self.images[f.read(300).split(b"\0")[0].decode()] = a
        self.maps.sort(key=lambda m: m[0])

    def read(self, a, n):
        for b, s, off, f in self.maps:
            if b <= a < b + s:
                f.seek(off + a - b); return f.read(min(n, b + s - a))
        return b""

    def sections(self, base):
        h = self.read(base, 32); n, size = struct.unpack_from("<II", h, 16)
        c, p, out = self.read(base + 32, size), 0, []
        for _ in range(n):
            cmd, cs = struct.unpack_from("<II", c, p)
            if cmd == 0x19:
                ns = struct.unpack_from("<I", c, p + 64)[0]
                for i in range(ns):
                    q = p + 72 + 80 * i
                    s, g = c[q:q + 16].split(b"\0")[0].decode(), c[q + 16:q + 32].split(b"\0")[0].decode()
                    a, z = struct.unpack_from("<QQ", c, q + 32)
                    out.append((g + "," + s, a, z))
            p += cs
        return out


def literals(old, new):
    o, n = Cache(old), Cache(new)
    print("uuid", n.uuid)
    index = [(a, z, img, s) for img, b in o.images.items() for s, a, z in o.sections(b) if s.startswith("__TEXT") and z]
    index.sort()
    starts = [x[0] for x in index]
    ok = True
    for value, known in zip((1 / 24e6, 24e6), KNOWN):
        pat, got = struct.pack("<d", value), []
        for a in known:
            i = bisect.bisect_right(starts, a) - 1
            base, z, img, sec = index[i]
            assert base <= a < base + z and o.read(a, 8) == pat, hex(a)
            def all_of(c, b, z):
                d = c.read(b, z); return [b + k for k in range(0, len(d) - 7, 8) if d[k:k + 8] == pat]
            mine = all_of(o, base, z)
            cand = []
            for s, b2, z2 in n.sections(n.images[img]) if img in n.images else []:
                if s == sec: cand += all_of(n, b2, z2)
            if len(cand) == len(mine): pick = cand[mine.index(a)]
            else:
                near = o.read(a - 32, 72)
                score = lambda x: sum(p == q for p, q in zip(near, n.read(x - 32, 72)))
                pick = max(cand, key=score) if cand else 0
            same = pick and n.read(pick - 16, 40) == o.read(a - 16, 40)
            print(f"{hex(a)} {os.path.basename(img)} {sec} {len(mine)}/{len(cand)} -> {pick:#x} {'same neighbours' if same else 'CHECK'}")
            ok &= bool(pick); got.append(pick)
        print("{" + ", ".join(f"0x{x:X}" for x in got) + "},")
    print("all found" if ok else "NOT ALL FOUND")


if sys.argv[1] == "fetch": fetch(sys.argv[2], sys.argv[3])
else: literals(sys.argv[2], sys.argv[3])
