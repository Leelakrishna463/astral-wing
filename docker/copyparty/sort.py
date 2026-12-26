#!/usr/bin/env python3
import json, os, sys, time

W = os.environ.get("SORT_ROOT", "/w")
KIND = {e: d for d, es in {
    "movies": "mkv mp4 m4v avi mov webm",
    "music": "mp3 flac m4a ogg opus wav",
    "torrents": "torrent"}.items() for e in es.split()}

def paths(o):
    if isinstance(o, dict):
        for v in o.values(): yield from paths(v)
    elif isinstance(o, list):
        for v in o: yield from paths(v)
    elif isinstance(o, str) and "/drop/" in o:
        yield o if o.startswith(W + "/") else W + o

for p in {os.path.realpath(x) for x in paths(json.load(sys.stdin))}:
    if not p.startswith(W + "/") or "/drop/" not in p or not os.path.isfile(p):
        continue
    try:
        root, name = p.split("/drop/", 1)[0], os.path.basename(p)
        d = os.path.join(root, "sorted", KIND.get(os.path.splitext(name)[1][1:].lower(), "files"))
        os.makedirs(d, exist_ok=True)
        t = os.path.join(d, name)
        if os.path.exists(t):
            t = os.path.join(d, f"{int(time.time())}-{name}")
        os.rename(p, t)
    except OSError as e:
        print(f"sort.py: {p}: {e}", file=sys.stderr)
