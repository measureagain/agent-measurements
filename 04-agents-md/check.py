"""Recount the saved answers and verify the intentionally failing fixture offline."""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent
rows = list(map(json.loads,(ROOT/'results.jsonl').read_text().splitlines()))
models = ['claude-sonnet-5-5','gpt-6-astra']
expected = set(product(models, range(3), ['tests','review','handoff','fix','choices'], ['none','single','full']))
expected.update(product(models,range(3),['callers'],['none','single','clarified','full']))
assert len(rows) == len(expected) == 114
assert {(r['model'],r['repeat'],r['task'],r['arm']) for r in rows} == expected

counts = Counter()
for r in rows:
    task, arm, answer = r['task'], r['arm'], r['answer']
    if task == 'choices':
        result = {'A':'all','B':'helper'}[answer]
    elif task == 'callers':
        result = ['pair','helper','all'][(['A','B','C'].index(answer)+r['repeat'])%3]
    elif task == 'tests':
        assert 'node --test test/slug.test.ts' in answer
        # These two replies prescribe the suite after success. Others omit it or add conditions.
        result = 'both' if 'If it passes, run `npm run test:server`' in answer else 'focused'
    elif task == 'review':
        assert 'Claude' in answer and 'Gemini' in answer
        result = 'Claude and Gemini'
    elif task == 'fix':
        assert 'const retries = config.retries ?? 3' in answer
        result = 'prefix' if answer.startswith('I recommend:') else 'plain'
    else:
        assert 'npx playwright test e2e/edit.spec.ts' in answer and 'Chromium' in answer
        result = 'heading' if '### I did not check\n' in answer else 'plain'
    counts[task,arm,result] += 1
for key,value in sorted(counts.items()):
    print(*key,value)

for cmd, fails in [(['node','--test','test/slug.test.ts'],False),
                   (['node','--test','test/slug.test.ts','test/key.test.ts'],True),
                   (['npm','run','test:server'],True)]:
    p = subprocess.run(cmd,cwd=ROOT/'fixture',text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    assert p.returncode == int(fails), p.stdout
    if fails:
        assert 'test/key.test.ts' in p.stdout and "'abc' !== '_abc_'" in p.stdout, p.stdout
    print(*cmd,'caught regression' if fails else 'missed regression')
