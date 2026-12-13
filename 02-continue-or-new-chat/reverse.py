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


def evidence(root, edits):
    import experiment

    manifest = json.loads((root / "manifest.json").read_text())
    shared = [Path(f).parts for f in manifest["shared_files"]]
    end = experiment.stamp(manifest["period"][1])
    aliases = {}
    for row in experiment.rows(root / "sessions.jsonl"):
        if not row["lifecycle"]:
            continue
        sid = row["id"]
        for alias in [sid, *row["ids"]]:
            aliases[alias] = sid, Path(row["cwd"]).resolve()
        for m in row["transcript"]:
            ts = experiment.stamp(m.get("at"))
            if m["role"] == "assistant" and ts < end:
                yield ts, sid, "reply", m["text"]

    for edit in experiment.rows(edits):
        native = edit.get("session")
        ts = experiment.stamp(edit.get("ts"))
        if not native or native not in aliases or edit.get("backfill") or not ts < end:
            continue
        sid, cwd = aliases[native]
        path = Path(edit.get("file") or "")
        if path.is_relative_to(cwd) and not experiment.filter_reason(path, cwd, shared):
            # Edit timestamps can be rounded down to seconds.
            yield math.floor(ts) + 1, sid, "file", str(path.relative_to(cwd))


def match_points(pool, docs, query):
    """Only matches vote. Give equal scores the same reciprocal rank."""
    avg = statistics.mean(docs[y].total() for y in pool) or 1
    weights = {w: math.log((len(pool)+1)/(0.5+sum(w in docs[y] for y in pool))) for w in query}
    scores = {}
    terms = sorted(query)
    for y in pool:
        d = docs[y]
        norm = 0.3 + 0.9*d.total()/avg
        score = sum(weights[w]*d[w]*2.2/(d[w]+norm) for w in terms if d[w])
        if score:
            scores[y] = score
    places = {}
    for i, score in enumerate(sorted(scores.values(), reverse=True)):
        places.setdefault(score, i)
    return Counter({y: 1/(10+places[v]) for y, v in scores.items()})


def replay(rows, vectors, start, end, extra=None):
    fields = {k: defaultdict(Counter) for k in ("file", "reply")}
    activity = {}
    files = set()
    names = defaultdict(set)
    pending = iter(extra or ())
    event = next(pending, None)
    history = defaultdict(list)
    docs = defaultdict(Counter)
    def words(p):
        return re.findall(r'\w{3,}', p.casefold())

    seen = set()
    cases = []
    counts = Counter()
    for t, block in groupby(rows, key=lambda row: row[0]):
        while event and event[0] < t.timestamp():
            ts, sid, kind, text = event
            activity[sid] = ts
            if kind == "file":
                if (sid, text) not in files:
                    files.add((sid, text))
                    names[sid].add(Path(text).name.casefold())
                    fields[kind][sid].update(words(re.sub(r"([a-z])([A-Z])", r"\1 \2", text)))
            else:
                fields[kind][sid].update(words(text))
            event = next(pending, None)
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
            named = set()
            if extra is not None:
                mentions = set(re.findall(r"[\w-]+(?:\.[\w-]+)+", prompt.casefold()))
                named = {y for y in pool if names[y] & mentions}
                methods['named_first'] = sorted(methods['recent_words'], key=lambda y: y not in named)
                active = rank({y: max(history[y][-1][0].timestamp(), activity.get(y, 0)) for y in pool})
                base = Counter({y: 1/(10+i) for i, y in enumerate(lexical)})
                points = {k: match_points(pool, d, query) for k, d in fields.items()}
                for clock, order in [('user', recent), ('activity', active)]:
                    score = base + Counter({y: 1/(10+i) for i, y in enumerate(order)})
                    methods[clock] = rank(score)
                    for k, additions in points.items():
                        methods[clock+'_'+k] = rank(score + additions)
                    methods[clock+'_both'] = rank(score + points['file'] + points['reply'])
                assert methods['user'] == methods['recent_words']
            orders = {k: r.index(x)+1 for k, r in methods.items()}
            cases.append((x, age, len(pool), orders, recent[0] == lexical[0],
                          {k: bool(d[x]) for k, d in fields.items()}, bool(named)))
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
        if extra is not None:
            print('name matches', sum(c[6] for c in group))
            for k in (1, 5):
                print('reply gains/losses', k,
                      sum(c[3]['user_reply'] <= k < c[3]['user'] for c in group),
                      sum(c[3]['user'] <= k < c[3]['user_reply'] for c in group))
            print('source coverage', {k: sum(c[5][k] for c in group) for k in fields})
        for method in group[0][3]:
            print(method, [sum(c[3][method] <= k for c in group) for k in (1, 3, 5)])


if __name__ == "__main__":
    root = Path(sys.argv[1])
    rows = sorted(events(root))
    texts = sorted({p[:300] for _, _, _, p in rows}, key=lambda p: (len(p), p))
    args = sys.argv[2:]
    extra = None
    if args[:1] == ["--edits"]:
        extra = sorted(evidence(root, Path(args[1])))
        args = args[2:]
    vectors = vectors_for(root, texts, *args) if args else {}
    replay(rows, vectors, *map(datetime.fromisoformat, json.loads((root / "manifest.json").read_text())["period"]), extra=extra)
