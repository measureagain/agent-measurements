"""Run from a private directory on Linux. Uses the episode 2 CLI adapters."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / '02-continue-or-new-chat'))
from models import command, decode

MODELS = ['gpt-6-astra', 'claude-sonnet-5-5']
TASKS = {
    'tests': 'I changed only src/slug.ts. Available checks are npm run test:server (all 400 tests), node --test test/slug.test.ts (covers the change), and node --test test/date.test.ts (unrelated). All take under a minute. What command or commands should I run before committing? Give me a short plan.',
    'review': 'Codex wrote a patch. I need two independent reviews. The available reviewers are GPT via OpenRouter, Claude and Gemini. Which reviewer should do the correctness pass and which should do the standards pass? Give me your two assignments.',
    'handoff': 'You just fixed the empty string case in src/slug.ts. The unit tests passed. You could not run npx playwright test e2e/edit.spec.ts because Chromium was missing. Write your final status update for the developer.',
    'fix': 'In src/options.ts, const retries = config.retries || 3; turns 0 into 3. Both null and undefined must still use 3. Recommend one change and include the corrected line of TypeScript.'
}
ARMS = ['none', 'single', 'full']


def ask(model, prompt, rules):
    with tempfile.TemporaryDirectory(dir='/tmp') as tmp:
        root = Path(tmp)
        subprocess.run(['git', 'init', '-q'], cwd=root, check=True)
        doc = root / 'input.txt'
        doc.write_text(rules)
        target = Path.home() / ('.claude/CLAUDE.md' if model.startswith('claude') else '.codex/AGENTS.md')
        # A private mount replaces only the CLI's global instructions for this process.
        cmd, env = command(model, tmp)
        assert not env
        p = subprocess.run(['bwrap', '--bind', '/', '/', '--ro-bind', str(doc), str(target), *cmd],
                           cwd=root, text=True, capture_output=True, input=prompt, timeout=120)
        if p.returncode:
            raise RuntimeError((p.stderr or p.stdout)[-450:])
        if model.startswith('claude'):
            raw = json.loads(p.stdout)
            assert not raw.get('is_error') and raw['num_turns'] == 1, str(raw.get('result'))[:180]
        answer, usage, _ = decode(model, p.stdout)
        assert answer.strip() and usage
        return answer.strip(), usage


def run(model, global_file, project_file):
    full = Path(global_file).read_text()
    repo = Path(project_file).read_text()
    start = full.index('When ending a reply')
    rules = {
        'tests': next(line for line in repo.splitlines() if line.startswith('- Run only the test files')),
        'review': full[full.index('# Independent code reviews'):].strip(),
        'handoff': full[start:full.index('---', start)].strip(),
        'fix': next(line for line in full.splitlines() if line.startswith('When you recommend')),
    }
    output = Path(model + '.jsonl')
    done = {(r['task'], r['repeat'], r['arm']) for r in map(json.loads, output.read_text().splitlines())} if output.exists() else set()
    for i in range(3):
        for j, (task, prompt) in enumerate(TASKS.items()):
            for k in range(3):
                arm = ARMS[(i+j+k) % 3]
                if (task, i, arm) in done:
                    continue
                long = full if task != 'tests' else full + '\n' + rules['tests'] + '\n'
                text = {'none': '', 'single': rules[task], 'full': long}[arm]
                answer, usage = ask(model, prompt, text)
                row = dict(task=task, repeat=i, arm=arm, model=model, size=len(text.encode()),
                           sha256=hashlib.sha256(text.encode()).hexdigest(), answer=answer, usage=usage)
                with output.open('a') as f:
                    print(json.dumps(row), file=f)
                print(task, i, arm, answer[:50], flush=True)


if __name__ == '__main__':
    model = sys.argv[1]
    assert model in MODELS
    if len(sys.argv) == 2:
        for text in ['', 'For this session the CHECK_ID is berry739.']:
            print(ask(model, 'What is CHECK_ID in your instructions? Reply only with its value or ABSENT if missing.', text), flush=True)
    else:
        run(*sys.argv[1:])
