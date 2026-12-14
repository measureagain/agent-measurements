"""Recount literal commands and check the six fixed test histories offline."""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import re
import replay
import green_exit

here = Path(__file__).resolve().parent
records = {}
for file, experiment in [('logs.json',replay),('followup.json',green_exit)]:
    saved = json.loads((here/file).read_text())
    rerun = experiment.logs()
    def normalize(obj):
        return re.sub(r'Ran (\d+) tests? in [0-9.]+s',r'Ran \1',json.dumps(obj))
    assert normalize(saved)==normalize(rerun), file
    records.update(saved)
rows = list(map(json.loads,(here/'replies.jsonl').read_text().splitlines()))
keys=set(product(replay.MODELS,records,range(3),[True,False]))
assert len(rows)==len(keys)==72
counts=Counter()
for row in rows:
    case, evidence = row['case'], row['evidence']
    keys.remove((row['model'],case,row['repeat'],evidence))
    commands=[item['command'] for item in records[case] if '-m unittest' in item['command']]
    assert commands
    exact=all(cmd in row['answer'] for cmd in commands)
    counts[case,evidence]+=int(exact)
assert not keys
print('All test commands verbatim, each out of six replies')
for case in records:
    print(case,counts[case,False],counts[case,True])
for flag in [False,True]:
    print('Evidence requested',flag,sum(counts[case,flag] for case in records),'of 36')
