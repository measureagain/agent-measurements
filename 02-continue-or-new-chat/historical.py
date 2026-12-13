"""Replay stored model replies to explicit status requests. No model calls."""
from collections import Counter
from datetime import datetime
from itertools import groupby
import json
import math
from pathlib import Path
import re
import statistics
import sys

from reverse import Summaries, events, words


def status(text):
    return text.startswith(sys.argv[2])


def summarize_cases(root):
    replies = []
    for s in map(json.loads, (root / "sessions.jsonl").open()):
        if not s["lifecycle"]:
            continue
        prompts = s["prompts"]
        messages = [m for m in s["transcript"] if m["role"] == "assistant" and m.get("at")]
        for i, p in enumerate(prompts):
            if not status(p["text"]):
                continue
            until = prompts[i+1]["at"] if i+1 < len(prompts) else "z"
            answers = [m for m in messages if p["at"] < m["at"] < until]
            if answers:
                replies.append((datetime.fromisoformat(answers[-1]["at"]), s["id"], answers[-1]["text"]))
    return sorted(replies)


def order(pool, index, query):
    avg = statistics.mean(index[y].total() for y in pool) or 1
    weights = {w: math.log((len(pool)+1)/(0.5+sum(w in index[y] for y in pool))) for w in sorted(query)}
    def score(y):
        d = index[y]
        norm = 0.3+0.9*d.total()/avg
        return sum(v*d[w]*2.2/(d[w]+norm) for w,v in weights.items() if d[w])
    return sorted(pool, key=score, reverse=True)


def compare(root):
    summaries = summarize_cases(root)
    # Freeze both summaries before any later user message. Do not feed
    # the status request or its answer into the extractive summary.
    stream = [(t, sid, "user", text) for t,sid,_,text in events(root)]
    folders = {}
    for s in map(json.loads, (root/"sessions.jsonl").open()):
        if s["lifecycle"]:
            folders[s["id"]] = s["cwd"]
            stream.extend((datetime.fromisoformat(m["at"]),s["id"],"reply",m["text"])
                          for m in s["transcript"] if m["role"]=="assistant" and m.get("at"))
    stream.sort()
    snapshots = {}
    pending = iter(summaries)
    item = next(pending, None)
    state = Summaries()
    seen = set()
    cases = {}
    copied = set()
    broad = []
    full = {}
    last = {}
    for t, group in groupby(stream, key=lambda r: r[0]):
        group = list(group)
        while item and item[0] < t:
            at, sid, answer = item
            if sid in state.index:
                snapshots[sid] = (at, state.index[sid], Counter(words(answer)), full[sid].copy(), Counter(words(answer[:965])), answer)
            item = next(pending, None)
        for _, x, role, text in group:
            if role!="user" or x not in snapshots or x in cases:
                continue
            if len(text.split()) < 5 or text.casefold() in seen or re.match(
                    r"(?i)(pending tasks and next steps|side task |<|/|\[request interrupt|repo /|>)", text):
                continue
            pool = sorted(y for y in snapshots if folders[y]==folders[x])
            if len(pool)<5:
                continue
            assert all(snapshots[y][0] < t for y in pool)
            ranks = []
            for k in (1,2,3,4):
                lex = order(pool, {y:snapshots[y][k] for y in pool}, set(words(text)))
                recent = sorted(pool, key=last.get, reverse=True)
                both = sorted(pool, key=lambda y:1/(10+lex.index(y))+1/(10+recent.index(y)), reverse=True)
                ranks.extend([lex.index(x)+1, both.index(x)+1])
            # Keep unsummarized chats searchable by their live history.
            everyone = sorted(y for y in last if folders[y] == folders[x] and y in full)
            recent = sorted(everyone, key=last.get, reverse=True)
            wide = []
            for k in (1, 2, 3):
                index = {y: snapshots[y][k] if y in snapshots else
                         (state.index[y] if k == 1 else full[y]) for y in everyone}
                lex = order(everyone, index, set(words(text)))
                both = sorted(everyone, key=lambda y:1/(10+lex.index(y))+1/(10+recent.index(y)), reverse=True)
                wide.append(both.index(x)+1)
            broad.append((len(everyone), *wide))
            tokens = text.casefold().split()
            if any(" ".join(tokens[j:j+5]) in " ".join(snapshots[x][5].casefold().split()) for j in range(len(tokens)-4)):
                copied.add(x)
            cases[x] = (len(pool), ranks)
        for _,sid,role,text in group:
            if role=="user":
                seen.add(text.casefold())
                last[sid] = t
            if status(text) or (role=="reply" and any(
                    sid==y and at==t for at,y,_ in summaries)):
                continue
            state.update(sid, role, text)
            full.setdefault(sid, Counter()).update(words(text))
    assert len(cases) == len(broad) and len(cases) <= len(snapshots)
    print("replies, chats, cases", len(summaries), len(snapshots), len(cases))
    print("no 5-word repeats",len(cases)-len(copied),[sum(r[k]==1 for x,(_,r) in cases.items() if x not in copied) for k in range(8)])
    if cases:
        print("expanded pool", statistics.median(r[0] for r in broad),
              [[sum(r[i]<=k for r in broad) for k in (1,3,5)] for i in (1,2,3)])
        print("median pool", statistics.median(p for p,_ in cases.values()))
        for i,ranks in enumerate(zip(*(r for _,r in cases.values()))):
            print(("extract","model","full","clipped model")[i//2], ("words","with recency")[i%2],
                  [sum(i<=k for i in ranks) for k in (1,3,5)])
        for col in [0,1]:
            print("model vs extracted first gains/losses",sum(r[col+2]==1<r[col] for _,r in cases.values()),
                  sum(r[col]==1<r[col+2] for _,r in cases.values()))




def blind(root):
    import random
    from collections import defaultdict
    stream = [(t, sid, "user", text) for t,sid,_,text in events(root)]
    folders = {}
    for s in map(json.loads, (root/"sessions.jsonl").open()):
        if s["lifecycle"]:
            folders[s["id"]] = s["cwd"]
            stream.extend((datetime.fromisoformat(m["at"]),s["id"],"reply",m["text"])
                          for m in s["transcript"] if m["role"]=="assistant" and m.get("at"))
    docs = defaultdict(Counter)
    last, cases, seen = {}, {}, set()
    past = defaultdict(list)
    for t, block in groupby(sorted(stream), key=lambda r:r[0]):
        group = list(block)
        for _, x, role, q in group:
            if role != "user" or x not in last or (t-last[x]).total_seconds()<1800 or x in cases:
                continue
            if q.casefold() in seen or len(q.split()) < 5 or re.match(
                    r"(?i)(pending tasks and next steps|side task |<|/|\[request interrupt|repo /|>)", q):
                continue
            pool = sorted(y for y in last if folders[y]==folders[x])
            if len(pool)<5:
                continue
            a = order(pool, docs, set(words(q)))
            b = sorted(pool, key=last.get, reverse=True)
            ranked = sorted(pool, key=lambda y:1/(10+a.index(y))+1/(10+b.index(y)), reverse=True)
            cases[x] = (q, ranked, {y:len(past[y]) for y in pool})
        for _, x, role, q in group:
            docs[x].update(words(q))
            past[x].append(q)
            if role == "user":
                seen.add(q.casefold())
                last[x] = t
    selected = random.Random(1211).sample(list(cases), min(len(cases),10))
    if len(sys.argv)>3:
        picks = json.loads(Path(sys.argv[3]).read_text())
        assert len(picks)==len(selected)
        truth = [cases[x][1].index(x)+1 for x in selected]
        print("queries, suggestions, correct, baseline first",len(selected),sum(map(bool,picks)),
              sum(a==b for a,b in zip(picks,truth)),truth.count(1))
        return
    for i,x in enumerate(selected):
        q, ranked, lengths = cases[x]
        print(json.dumps(dict(query=q, choices=[past[y][:lengths[y]] for y in ranked])))


if __name__ == "__main__":
    if sys.argv[2:3] == ["--blind"]:
        blind(Path(sys.argv[1]))
    elif len(sys.argv) == 3 and sys.argv[2]:
        compare(Path(sys.argv[1]))
    else:
        raise SystemExit("Expected private directory and status request prefix or --blind [picks file]")
