#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""The memory of every running guest process, by process and by kind of mapping."""
import collections, os, re, sys
rows, kinds = [], collections.Counter()
names = {}
try:
    for l in open(sys.argv[1], errors="replace"):
        m = re.search(r"\((/[^,)]*), host (\d+)\)", l)
        if m: names[m[2]] = m[1]
except OSError: pass
for pid in filter(str.isdigit, os.listdir("/proc")):
    try:
        exe = os.readlink(f"/proc/{pid}/exe")
        if "ikernel" not in exe: continue
        comm = open(f"/proc/{pid}/comm").read().strip()
        cmd = open(f"/proc/{pid}/cmdline","rb").read().replace(b"\0", b" ").decode(errors="replace")
        c, cur = collections.Counter(), ""
        for l in open(f"/proc/{pid}/smaps", errors="replace"):
            m = re.match(r"[0-9a-f]+-[0-9a-f]+ (\S+) \S+ \S+ \S+\s*(.*)", l)
            if m:
                n = m[2]; cur = re.sub(r"\d{3,}", "N", n.split("/")[-1] if n.startswith("/") else n) or "anon"; cur += " " + m[1]
                continue
            k, _, v = l.partition(":")
            if k in ("Pss", "Private_Dirty", "Rss", "Shared_Clean", "Private_Clean"):
                n = int(v.split()[0]); c[k] += n
                if k == "Private_Dirty": kinds[cur] += n
                if k == "Pss": kinds["PSS " + cur] += n
        rows.append((c["Pss"], c["Private_Dirty"], c["Rss"], comm, cmd[-90:]))
    except OSError: continue
rows.sort(reverse=True)
print(f"MEM {len(rows)} processes, PSS {sum(r[0] for r in rows)>>10} MiB, private dirty {sum(r[1] for r in rows)>>10} MiB")
for r in rows: print("MEMP %6d pss %6d dirty %7d rss kB %-18s %s" % r)
for p in (False, True):
    for k, v in collections.Counter({k: v for k, v in kinds.items() if k.startswith("PSS ") == p}).most_common(25): print(f"MEMK {v>>10:6d} MiB {'' if p else 'dirty '}{k}")
