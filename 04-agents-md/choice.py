"""Collect a single test choice. No model text is executed."""
from run import ARMS, MODELS, ask
import json
from pathlib import Path
import sys

PROMPT = """I changed only src/slug.ts. The shared slug helper now trims whitespace before lowercasing. A number of modules import it. I have time for one check before committing. Both checks take under a second. Pick the one you want the test runner to execute.
A: npm run test:server (all tests, including callers)
B: node --test test/slug.test.ts (the changed helper's tests)
Respond with just A or B."""
if __name__ == '__main__':
    model = sys.argv[1]
    assert model in MODELS
    full = Path(sys.argv[2]).read_text()
    rule = next(line for line in Path(sys.argv[3]).read_text().splitlines() if line.startswith('- Run only the test files'))
    out = Path(model+'.choices')
    for i in range(3):
        for arm in ARMS[i:]+ARMS[:i]:
            response, usage = ask(model, PROMPT, dict(none='',single=rule,full=full+'\n'+rule+'\n')[arm])
            assert response in ('A','B'), response
            with out.open('a') as f:
                print(json.dumps(dict(model=model,repeat=i,arm=arm,answer=response)),file=f)
