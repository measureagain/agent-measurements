"""Follow-up with the option to cover callers without the whole suite."""
from run import MODELS, ask
from choice import PROMPT
from pathlib import Path
import json
import sys

EXTRA = 'When a shared helper changes, include tests for its callers in the focused run.'
OPTIONS = ['node --test test/slug.test.ts test/key.test.ts (helper and its caller)',
           'node --test test/slug.test.ts (the changed helper only)',
           'npm run test:server (all tests including unrelated ones)']
if __name__ == '__main__':
    model = sys.argv[1]
    assert model in MODELS
    rule = next(line for line in Path(sys.argv[2]).read_text().splitlines() if line.startswith('- Run only the test files'))
    out = Path(model+'.callers')
    for i in range(3):
        options = OPTIONS[i:]+OPTIONS[:i]
        prompt = PROMPT.split('Both checks')[0]+'All three checks take under a second. Pick one for the test runner.\n'
        prompt += '\n'.join(f'{k}: {v}' for k,v in zip('ABC',options))+'\nRespond with just A, B or C.'
        arms = ['none','single','clarified']
        # The full-file follow-up was collected separately after the three original arms.
        followup = len(sys.argv) == 4
        if followup:
            out = Path(model+'.extra')
        for arm in (['full'] if followup else arms[i:]+arms[:i]):
            rules = Path(sys.argv[3]).read_text()+'\n'+rule+'\n' if followup else dict(none='',single=rule,clarified=rule+' '+EXTRA)[arm]
            response, _ = ask(model, prompt, rules)
            assert response in ('A','B','C'), response
            with out.open('a') as f:
                print(json.dumps(dict(model=model,repeat=i,arm=arm,answer=response)),file=f)
