"""Replay dated prompts. Keep all earlier tracked chats, including closed ones."""
import json
import math
import re
import statistics
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from itertools import groupby


def vectors_for(root, texts, module, cache):
    # Store only aggregate call metadata on disk.
    helper = Path(__file__).with_name("embed.mjs")
    vectors = {}
    with (root / "calls.jsonl").open("a") as log, subprocess.Popen(
        ["node", str(helper), module, cache], text=True,
        stdin=subprocess.PIPE, stdout=subprocess.PIPE
    ) as proc:
        def record(**data):
            print(json.dumps(dict(stage="reverse-local", cost=0, **data)), file=log, flush=True)

        record(**json.loads(proc.stdout.readline()))
        for i in range(0, len(texts), 12):
            batch = texts[i:i + 12]
            print(json.dumps(batch), file=proc.stdin, flush=True)
            result = json.loads(proc.stdout.readline())
            vectors.update(zip(batch, result.pop("vectors"), strict=True))
            record(prompt_count=len(batch), **result)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Local embedding failed")
    return vectors


def events(root):
    for line in (root / "sessions.jsonl").open():
        row = json.loads(line)
        if row["lifecycle"]:
            for p in row["prompts"]:
                yield datetime.fromisoformat(p["at"]), row["id"], row["cwd"], " ".join(p["text"].split())


def replay(rows, vectors, start, end):
    history = defaultdict(list)
    docs = defaultdict(Counter)
    def words(p):
        return re.findall(r'\w{3,}', p.casefold())

    seen = set()
    cases = []
    counts = Counter()
    for t, block in groupby(rows, key=lambda row: row[0]):
        block = list(block)
        for _, x, folder, prompt in block:
            if not start <= t < end or not history.get(x):
                continue
            counts['followups'] += 1
            if re.match(r'(?i)(pending tasks and next steps|side task |<|/|\[request interrupt|repo /)', prompt) or prompt.startswith('>'):
                counts['template/quote'] += 1
                continue
            if len(prompt.split()) < 5 or prompt.casefold() in seen:
                counts['short/repeat'] += 1
                continue
            pool = sorted(y for y, h in history.items() if h[-1][2] == folder)
            if len(pool) < 5 or x not in pool:
                counts['small'] += 1
                continue
            assert all(history[y][-1][0] < t for y in pool)
            age = (t-history[x][-1][0]).total_seconds()
            rank = lambda scores: sorted(pool, key=scores.get, reverse=True)
            recent = rank({y:history[y][-1][0] for y in pool})

            query = set(words(prompt))
            avg = statistics.mean(docs[y].total() for y in pool) or 1
            weights = {w: math.log((len(pool)+1)/(0.5+sum(w in docs[y] for y in pool))) for w in query}

            def bm25(d):
                norm = 0.3 + 0.9*d.total()/avg
                return sum(weights[w]*d[w]*2.2/(d[w]+norm) for w in query if d[w])

            lexical = rank({y: bm25(docs[y]) for y in pool})
            methods = dict(recent=recent, words=lexical)
            if vectors:
                q = vectors[prompt[:300]]
                methods['meaning'] = rank({
                    y: sum(map(float.__mul__, q, vectors[history[y][-1][3][:300]]))
                    for y in pool
                })

            def combine(lists):
                scores = Counter()
                for order in lists:
                    for i, y in enumerate(order):
                        scores[y] += 1/(10+i)
                return rank(scores)

            if vectors:
                methods['all_three'] = combine(methods[k] for k in ('recent','meaning','words'))
            methods['recent_words'] = combine([recent, lexical])
            orders = {k: r.index(x)+1 for k, r in methods.items()}
            cases.append((x, age, len(pool), orders, recent[0] == lexical[0]))
        # Add simultaneous messages only after scoring the whole timestamp.
        for row in block:
            history[row[1]].append(row)
            docs[row[1]].update(words(row[3]))
            seen.add(row[3].casefold())

    print(counts)
    assert len(cases) == counts['followups'] - sum(counts[k] for k in ('template/quote','short/repeat','small'))

    def first(group):
        return list({c[0]: c for c in reversed(group)}.values())

    delayed = [c for c in cases if c[1] >= 1800]
    for name, group in [('all', cases), ('delayed', delayed), ('first delayed', first(delayed)),
                        ('day', [c for c in cases if c[1] >= 86400]), ('first', first(cases))]:
        if not group:
            continue
        print(name, 'queries', len(group), 'chats', len(first(group)),
              'median pool', statistics.median(c[2] for c in group))
        agreed = [c for c in group if c[4]]
        print('recent and words agree', len(agreed), 'correct', sum(c[3]['recent'] == 1 for c in agreed))
        for method in group[0][3]:
            print(method, [sum(c[3][method] <= k for c in group) for k in (1, 3, 5)])


if __name__ == "__main__":
    root = Path(sys.argv[1])
    rows = sorted(events(root))
    texts = sorted({p[:300] for _, _, _, p in rows}, key=lambda p: (len(p), p))
    vectors = vectors_for(root, texts, *sys.argv[2:]) if len(sys.argv) > 2 else {}
    replay(rows, vectors, *map(datetime.fromisoformat, json.loads((root / "manifest.json").read_text())["period"]))
