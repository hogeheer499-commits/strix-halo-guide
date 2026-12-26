"""Recompute the December 25 tables with the Python standard library."""
from collections import defaultdict
import json
from pathlib import Path
from statistics import mean, median
from prompts import document

def records(name):
    for line in Path(__file__).with_name(name + ".jsonl").read_text().splitlines():
        yield json.loads(line)

def span(values):
    return f"{min(values):.1f} to {max(values):.1f}"

for build in ("b12321", "b13682"):
    rows = [r for r in records("batched") if r["build"] == build]
    pairs = defaultdict(dict)
    for r in rows:
        assert r["pp"] == 512 and r["tg"] == 128
        pairs[r["start"], r["pair"]][r["pl"]] = r["speed_tg"]
    assert len(rows) == 12 and len(pairs) == 6
    a, b = [mean(p[n] for p in pairs.values()) for n in (8, 9)]
    print(build, f"{a:.2f} {b:.2f} tok/s, change {100*(b/a-1):+.2f}%")
    for pair in (1, 2):
        print("  pair", pair, "changes (%)", span([100*(p[9]/p[8]-1) for (_, i), p in pairs.items() if i == pair]))

for version in ("0.40.21", "0.40.25"):
    rows = [r for r in records("ollama") if r["ollama"] == version]
    assert len(rows) == 45 and all(r["done"] == "stop" for r in rows)
    code = [r for r in rows if r["task"] == "code"]
    print(version, "first", span([r["tps"] for r in code if not r["repeat"]]),
          "later", span([r["tps"] for r in code if r["repeat"]]))
    print("  first two by start", span([mean(r["tps"] for r in code if r["start"] == i and r["repeat"] < 2) for i in (1, 2, 3)]))
    for task in ("code", "short", "prose"):
        print(" ", task, round(median(r["tps"] for r in rows if r["task"] == task), 1))

for engine in ("ollama", "gufo"):
    groups = defaultdict(list)
    for r in records("documents"):
        if r["engine"] != engine:
            continue
        assert r["own"] == document(r["person"], r["round"], str(r["start"]))[0]
        assert r["finish"] == "stop"
        groups[r["start"], r["round"]].append(r)
    assert len(groups) == 9
    for g in groups.values():
        assert len(set(r["person"] for r in g)) == 5
        assert len(set(r["group_seconds"] for r in g)) == 1
        for r in g:
            assert [q["own"] for q in g if q["own"] in r["answer"]] == [r["own"]]
    seconds = [g[0]["group_seconds"] for g in groups.values()]
    print(engine, "median", round(median(seconds), 1), "range", span(seconds),
          "last first text", round(median(max(r["wait"] for r in g) for g in groups.values()), 1))
