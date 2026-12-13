"""Sample previously unscored openings and inspect only earlier messages."""
from collections import Counter
from datetime import datetime
import json
from pathlib import Path
import random
import re
import sys

from historical import order
from reverse import words


def load(name):
    return json.loads((root/name).read_text())


def sample():
    old = {a['case'] for b in load('blind-detect-batches.json') for a in b}
    pool = []
    for x, a in context.items():
        q = a['first_prompt'].strip()
        if x in old or len(q) > 600 or not a['older'] or len(q.split()) < 4:
            continue
        if re.match(r'(?i)(several ai|investigate the|code review|do not use|discover the|work on issue|repo /|implement |daily brief|you are|read.only|<|reply with|use the|you work|pasted text|run |review |test |verify |follow up on this task|pending tasks)',q):
            continue
        pool.append(x)
    return random.Random(1213).sample(sorted(pool),min(16,len(pool)))


def inspect(x):
    start = context[x]['started']
    def before(m):
        return m.get('at') and datetime.fromisoformat(m['at']).timestamp() < start
    prompts = {y:[p for p in s['prompts'] if before(p)] for y,s in sessions.items()
               if s['cwd']==sessions[x]['cwd'] and y!=x}
    pool = sorted(y for y in prompts if prompts[y])
    messages = {y:sorted(prompts[y]+[m for m in sessions[y]['transcript']
                                     if m['role']=='assistant' and before(m)], key=lambda m:m['at']) for y in pool}
    docs = {y:Counter(words(' '.join(m['text'] for m in messages[y]))) for y in pool}
    q = context[x]['first_prompt']
    lex = order(pool, docs, set(words(q)))
    recent = sorted(pool,key=lambda y:prompts[y][-1]['at'],reverse=True)
    ranked = sorted(pool,key=lambda y:1/(10+lex.index(y))+1/(10+recent.index(y)),reverse=True)
    assert x not in ranked and all(before(m) for y in ranked for m in messages[y])
    return q, ranked, messages


root = Path(sys.argv[1])
context = load('context.json')
sessions = {s['id']:s for s in map(json.loads,(root/'sessions.jsonl').open()) if s['lifecycle']}
selected = sample()
choices = load("three-way-decisions.json") if sys.argv[2:] == ["counts"] else None
if choices is not None and len(choices) != len(selected):
    raise ValueError("Expected one decision per opening")
counts = Counter()
for i,x in enumerate(selected,1):
    q,ranked,messages = inspect(x)
    if choices is not None:
        parts = choices[i-1].split()
        if parts == ["fresh"]:
            counts["fresh"] += 1
        elif len(parts)==2 and parts[0] in ("continue","note") and 1 <= int(parts[1]) <= len(ranked):
            counts[parts[0]] += 1
            counts["source ranked first"] += int(parts[1]) == 1
        else:
            raise ValueError(f"Invalid choice at position {i}")
        continue
    if sys.argv[2:]==["top"]:
        print(i,[(len(messages[y]),messages[y][0]["text"][:37].replace("\n"," ")) for y in ranked[:3]])
        continue
    if sys.argv[2:]==["after"]:
        if not (root/"three-way-decisions.json").is_file():
            raise SystemExit("Record decisions before reading later turns")
        a=sessions[x]
        later=[m["text"] for m in a["transcript"] if m["role"]=="assistant"]
        print(i, len(later), later[-1][:150].replace("\n"," ") if later else "-", [p["text"][:55].replace("\n"," ") for p in a["prompts"][1:3]])
        continue
    if len(sys.argv)==2:
        print(i,q.strip().replace('\n',' '),len(ranked))
    else:
        if str(i) not in sys.argv[3:]:
            continue
        for j,y in enumerate(ranked,1):
            matches = [m for m in messages[y] if re.search(sys.argv[2],m['text'],re.I)]
            if matches:
                text=matches[-1]['text']
                k=re.search(sys.argv[2],text,re.I).start()
                print(i,j,len(messages[y]),text[max(0,k-25):k+66].replace('\n',' '))

if choices is not None:
    print(dict(counts))
