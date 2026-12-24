#!/usr/bin/env python3
"""Extract compiler errors from an xcodebuild log, grouped by message."""
import re
import sys
from collections import Counter, defaultdict

path = sys.argv[1] if len(sys.argv) > 1 else "build.log"
try:
    lines = open(path, errors="replace").read().splitlines()
except FileNotFoundError:
    print("no build log")
    raise SystemExit(0)

err_re = re.compile(r"^(.+?\.swift):(\d+):(\d+): (error|warning): (.*)$")
errors = []
for line in lines:
    m = err_re.match(line.strip())
    if m and m.group(4) == "error":
        errors.append((m.group(1), int(m.group(2)), m.group(5)))

# Non-Swift fatal errors (linker, packaging, SPM, signing...)
other = [
    l.strip()
    for l in lines
    if ("error:" in l or "fatal error" in l or "BUILD FAILED" in l)
    and not err_re.match(l.strip())
]

print(f"swift errors: {len(errors)}")
print(f"other error lines: {len(other)}")
print()
counter = Counter(msg for _, _, msg in errors)
print("== errors by message ==")
for msg, count in counter.most_common(120):
    print(f"{count:5d}  {msg}")
print()
print("== first example per message ==")
seen = set()
for f, ln, msg in errors:
    if msg in seen:
        continue
    seen.add(msg)
    # shorten path
    short = f.split("/upstream/")[-1] if "/upstream/" in f else f
    print(f"{short}:{ln}: {msg}")
print()
print("== other errors (first 80) ==")
for l in other[:80]:
    print(l[:500])
