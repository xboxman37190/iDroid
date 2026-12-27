#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Fails unless every class in app/libs/runtime's jars is byte for byte the one published on Maven."""
import io, sys, urllib.request, zipfile
from pathlib import Path

C, G = "https://repo1.maven.org/maven2/", "https://dl.google.com/dl/android/maven2/"
LIBS = {
    "androidx-annotation-1.8.1.jar": G + "androidx/annotation/annotation-jvm/1.8.1/annotation-jvm-1.8.1.jar",
    "hiddenapibypass-6.2.jar": C + "org/lsposed/hiddenapibypass/hiddenapibypass/6.2/hiddenapibypass-6.2.aar",
    **{f"shizuku-{n}-13.1.5.jar": C + f"dev/rikka/shizuku/{n}/13.1.5/{n}-13.1.5.aar"
       for n in ("aidl", "api", "provider", "shared")},
}


def classes(data):
    z = zipfile.ZipFile(io.BytesIO(data))
    if "classes.jar" in z.namelist():
        z = zipfile.ZipFile(io.BytesIO(z.read("classes.jar")))
    return {n: z.read(n) for n in z.namelist() if n.endswith(".class")}


here = Path(__file__).resolve().parent.parent / "app/libs/runtime"
bad = [f"{j.name}: not a known library" for j in here.glob("*") if j.name not in LIBS]
for name, url in LIBS.items():
    ours = classes((here / name).read_bytes())
    with urllib.request.urlopen(url, timeout=60) as r:
        theirs = classes(r.read())
    differ = [n for n in ours if theirs.get(n) != ours[n]]
    print(f"{name}: {len(ours)} classes, {len(differ)} not as published")
    bad += [f"{name}: {n}" for n in differ]
sys.exit("\n".join(bad) if bad else 0)
