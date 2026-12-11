#!/usr/bin/env python3
import argparse
import bisect
import collections
from datetime import datetime
import itertools
import json
import math
import os
from pathlib import Path
import random
import re
import subprocess
import time

os.umask(0o077)
HERE = Path(__file__).resolve().parent
WINDOW = 1800
DAY = 86400
CUTOFF = 0.34


def stamp(value):
    try:
        return datetime.fromisoformat(value).timestamp()
    except (ValueError, TypeError):
        return float("nan")


def rows(path):
    for line in path.open():
        try:
            value = json.loads(line)
        except ValueError:
            yield {}
            continue
        yield value if isinstance(value, dict) else {}


def save(path, value):
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False) + "\n")
    tmp.replace(path)


def append(path, value):
    with path.open("a") as f:
        f.write(json.dumps(value, ensure_ascii=False) + "\n")


def private_directory(path):
    path = path.resolve(strict=True)
    if not path.is_dir() or path.stat().st_mode & 0o077 or any(
        (p / ".git").exists() for p in (path, *path.parents)
    ):
        raise ValueError("Expected a mode-700 run directory outside version control.")
    return path


def filter_reason(path, cwd, shared_paths=()):
    parts = path.parts
    if any(p in {".git", "node_modules", "__pycache__", "dist", "target", "coverage", ".cache", ".next"} for p in parts):
        return "generated/build/dependency"
    if any(p in {"test-results", "playwright-report", "playwright-artifacts", "blob-report"} for p in parts) or path.name in {"error-context.md", ".last-run.json"}:
        return "test run output"
    if any(p in {"fixtures", "__fixtures__", "test-fixtures", "__snapshots__"} for p in parts):
        return "fixtures/snapshots"
    if any(parts[-len(name):] == name for name in shared_paths):
        return "shared planning files"
    if path.is_dir() or path == cwd:
        return "directory"
    return None


def file_hint(prompt, files):
    basenames = collections.Counter(Path(f).name for f in files)
    return {f for f in files if any(re.search(r"(?<![\w./-])" + re.escape(name) + r"(?![\w./-])", prompt)
                                     for name in ([f, Path(f).name] if basenames[Path(f).name] == 1 else [f]))}


def closest_seconds(a, b):
    best = float("inf")
    for t in a:
        i = bisect.bisect_left(b, t)
        for other in b[max(0, i - 1):i + 1]:
            best = min(best, abs(other - t))
    return best


def sample_pairs(pairs, limit=300, seed=1211):
    groups = collections.defaultdict(list)
    for pair in pairs:
        groups[pair["stratum"]].append(pair)
    rng = random.Random(seed)
    sizes = {key: len(group) for key, group in groups.items()}
    allocations = {key: 0 for key in sizes}
    # One draw per nonempty stratum, then allocate remaining slots in proportion to remaining size.
    for _ in range(min(limit, len(pairs))):
        key = max((key for key in sorted(sizes) if allocations[key] < sizes[key]),
                  key=lambda key: (allocations[key] == 0, sizes[key] / (1 + allocations[key])))
        allocations[key] += 1
    selected = []
    for key in sorted(groups):
        drawn = rng.sample(groups[key], allocations[key])
        selected.extend({**pair, "weight": sizes[key] / len(drawn)} for pair in drawn)
    return sorted(selected, key=lambda p: p["key"]), {k: {"pool": sizes[k], "sample": allocations[k]} for k in sorted(sizes)}


def prepare(args):
    private = private_directory(args.private)
    start, end = stamp(args.start), stamp(args.end)
    assert start < end
    transcripts = {r["id"]: r for r in rows(private / "sessions.jsonl") if r.get("prompts")}
    aliases = {alias: r["id"] for r in transcripts.values() for alias in r["ids"]}
    folders = {sid: Path(r["cwd"]).resolve() for sid, r in transcripts.items()}
    opened = {sid: stamp(r["prompts"][0]["at"]) for sid, r in transcripts.items()}
    counts = collections.Counter()
    shared_paths = [Path(name).parts for name in args.shared_file if Path(name).parts]
    raw, retained = collections.defaultdict(list), collections.defaultdict(list)
    edits = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in rows(args.edits):
        ts = stamp(r.get("ts"))
        if not r or not math.isfinite(ts):
            counts["invalid"] += 1
            continue
        if r.get("backfill") or not r.get("session"):
            counts["backfill" if r.get("backfill") else "no session"] += 1
            continue
        path = Path(r.get("file") or "")
        if not path.is_absolute():
            counts["nonabsolute"] += 1
            continue
        if not start - 14 * DAY <= ts < end:
            continue
        if ts >= start:
            counts["usable in period"] += 1
        native = r["session"]
        sid = aliases.get(native, native)
        cwd = folders.get(sid)
        if ts >= start:
            raw[str(path)].append((ts, sid))
        reason = filter_reason(path, cwd, shared_paths)
        if reason:
            if ts >= start:
                counts[reason] += 1
            continue
        if ts >= start:
            retained[str(path)].append((ts, sid))
        if cwd and path.is_relative_to(cwd):
            edits[sid][str(path.relative_to(cwd))].append(ts)
    for files in edits.values():
        for times in files.values():
            times.sort()

    def short_pairs(by_path):
        result = set()
        for stream in by_path.values():
            stream.sort()
            recent = {}
            for ts, sid in stream:
                recent = {other: t for other, t in recent.items() if ts - t <= WINDOW}
                result.update(tuple(sorted((sid, other))) for other in recent if sid != other)
                recent[sid] = ts
        return result

    counts["30m same-file pairs without filters"] = len(short_pairs(raw))
    counts["30m same-file pairs after filters"] = len(short_pairs(retained))
    context = {}
    pairs = []
    texts = {}
    for x in sorted(transcripts, key=lambda sid: (opened[sid], sid)):
        at = opened[x]
        if not start <= at < end:
            continue
        if not transcripts[x]["lifecycle"]:
            counts["new openings excluded without session records"] += 1
            continue
        older = []
        context[x] = {"started": at, "first_prompt": transcripts[x]["prompts"][0]["text"], "older": older}
        for y in transcripts:
            if folders[x] != folders[y] or not 0 < at - opened[y] <= 14 * DAY:
                continue
            old = transcripts[y]
            closed = stamp(old.get("closedAt"))
            if not old["lifecycle"]:
                counts["pairs excluded without open/close records"] += 1
                continue
            if closed <= at:
                counts["pairs excluded by recorded close"] += 1
                continue
            before = [p["text"] for p in old["prompts"] if stamp(p["at"]) < at]
            files = sorted(f for f, times in edits[y].items() if times[0] < at)
            older.append({"id": y, "title": before[0].splitlines()[0][:120], "last_prompt": before[-1], "files": files})
            shared = edits[x].keys() & edits[y].keys()
            same_file = []
            for filename in sorted(shared):
                xt = [t for t in edits[x][filename] if t >= at]
                if not xt:
                    continue
                yt = edits[y][filename]
                gap = closest_seconds(xt, yt)
                near = next(([a, b] for a in xt for b in yt[bisect.bisect_left(yt, a - WINDOW):bisect.bisect_right(yt, a + WINDOW)]), None) if gap <= WINDOW else None
                same_file.append({"file": filename, "closest_seconds": gap, "near": near})
            pairs.append({"x": x, "y": y, "key": f"{x}:{y}", "shared": same_file})
            texts.setdefault(context[x]["first_prompt"], len(texts))
            texts.setdefault(before[-1], len(texts))
        older.sort(key=lambda r: r["id"])

    cached = {}
    if args.reuse_scores:
        previous = json.loads(args.reuse_scores.read_text())
        cached = {r["key"]: r["cosine"] for r in previous}
        if not {r["key"] for r in pairs} <= cached.keys():
            raise ValueError("Previous scores do not cover the eligible pairs.")
        load, inference, vectors = {"loadSeconds": None}, None, []
    else:
        print(f"Embedding {len(texts)} distinct prompts across {len(pairs)} eligible pairs.", flush=True)
        vectors, inference = [], 0
        with subprocess.Popen(["node", str(HERE / "embed.mjs"), str(args.transformers), str(args.cache)],
                              text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as process:
            load = json.loads(process.stdout.readline())
            append(private / "calls.jsonl", {"stage": "embedding load", **load})
            prompts = list(texts)
            for offset in range(0, len(prompts), 8):
                batch = prompts[offset:offset + 8]
                process.stdin.write(json.dumps(batch) + "\n")
                process.stdin.flush()
                result = json.loads(process.stdout.readline())
                vectors.extend(result.pop("vectors"))
                inference += result["seconds"]
                append(private / "calls.jsonl", {"stage": "embedding", "prompt_count": len(batch), **result})
            process.stdin.close()
            assert process.wait() == 0
        assert len(vectors) == len(texts)
    lookups = {x: {y["id"]: y for y in data["older"]} for x, data in context.items()}
    candidates = []
    for p in pairs:
        x, y = p["x"], p["y"]
        first = context[x]["first_prompt"]
        last = lookups[x][y]["last_prompt"]
        p["cosine"] = cached[p["key"]] if args.reuse_scores else sum(
            a * b for a, b in zip(vectors[texts[first]], vectors[texts[last]], strict=True))
        if p["shared"] or p["cosine"] >= CUTOFF:
            p["stratum"] = ("30m file" if any(f["near"] for f in p["shared"]) else "file" if p["shared"] else "no file")
            p["stratum"] += " / " + ("cosine >= .42" if p["cosine"] >= .42 else "cosine .34–.42" if p["cosine"] >= CUTOFF else "cosine < .34")
            candidates.append(p)

    selected, allocation = sample_pairs(candidates)
    save(private / "pairs.json", selected)
    save(private / "context.json", context)
    save(private / "eligible.json", pairs)
    counts.update({"transcripts with timed first prompt": len(transcripts), "new chats": len(context), "eligible pairs": len(pairs),
                   "candidate pairs": len(candidates), "sample pairs": len(selected), "distinct embedded prompts": len(texts)})
    save(private / "counts.json", {"period": [args.start, args.end], "counts": counts, "strata": allocation,
                                 "embedding_load_seconds": load["loadSeconds"], "embedding_seconds": inference})
    print(json.dumps(counts, sort_keys=True))


def self_check():
    assert closest_seconds([100, 3700], [150, 3800]) == 50
    assert filter_reason(Path("/work/docs/shared.md"), Path("/work"), [("docs", "shared.md")]) == "shared planning files"
    assert filter_reason(Path("/work/src/src.py"), Path("/work")) is None
    assert file_hint("Change src/read.ts and config.py", {"src/read.ts", "one/config.py", "two/config.py"}) == {"src/read.ts"}
    pairs = [{"key": str(i), "stratum": "rare" if i < 10 else "common"} for i in range(500)]
    sampled, by_group = sample_pairs(pairs)
    assert len(sampled) == len({p["key"] for p in sampled}) == 300
    assert math.isclose(sum(p["weight"] for p in sampled), 500)
    assert by_group["rare"]["sample"] > 0
    print("Candidate self-check passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-check", action="store_true")
    parser.add_argument("--private", type=Path)
    parser.add_argument("--start")
    parser.add_argument("--end")
    parser.add_argument("--edits", type=Path)
    parser.add_argument("--transformers", type=Path)
    parser.add_argument("--cache", type=Path)
    parser.add_argument("--reuse-scores", type=Path)
    parser.add_argument("--shared-file", action="append", default=[], help="Private repo-relative path to omit. Repeat as needed.")
    args = parser.parse_args()
    if args.self_check:
        self_check()
    else:
        prepare(args)
