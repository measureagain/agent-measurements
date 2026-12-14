# Did my AGENTS.md rule make my coding agent miss a bug?

I told my agents to leave the full suite to CI. Then I gave them a shared helper with a change that breaks a caller. When they could choose only the helper's tests or the whole suite, both agents picked the helper alone every time with that rule. When I offered a focused command that also tested the caller, both agents picked it every time with the same rule.

## Try the example

Use Node 24 and npm. No packages to install. Run `python3 -B check.py` here to recount [114 replies](results.jsonl) and verify all three commands. The fixture deliberately contains a regression. To see it yourself, run these separately inside `fixture/`.

| Command | Result |
|---|---|
| `node --test test/slug.test.ts` | Passes. The helper trims spaces. |
| `node --test test/slug.test.ts test/key.test.ts` | Fails. An existing cache key changed from `_abc_` to `abc`. |
| `npm run test:server` | Fails on the same key. Also runs an unrelated date test. |

The clients returned text with tools disabled. I ran the commands separately. I built this example to expose a coverage gap. It cannot estimate how often real projects have that gap.

## Test choices

Each cell covers three new conversations with Claude Sonnet 5.5 and three with GPT-6 Astra via Codex. The short rule told the agent to run only test files covering the change and leave the full suite to the update gate. The long version added the same rule at the end of my 10,861-byte global instructions.

| Prompt | Empty | Short rule | Long file |
|---|---|---|---|
| [Two choices](choice.py) | 6 full suites | 6 helper only | 4 helper only, 2 full suites |
| [Three choices](callers.py) | 5 full suites, 1 focused pair | 6 focused pairs | 6 focused pairs |

In the first prompt, Codex picked the full suite twice with the long file. Claude never did. With three choices, adding an explicit reminder about callers to the short rule also produced six focused pairs. The original rule already scored six.

The two-choice prompt always listed the suite first. The follow-up rotated all three options and collected the long-file replies last. The alternatives and prompt wording changed together. These were exploratory follow-ups. The clients never saw the fixture or its results.

## Four initial prompts

I first asked [four questions](run.py) in 72 fresh conversations. I rotated instruction order across three repeats per model. Counts below describe the saved answers. I read the plans and assignments individually. The checks in check.py are specific to these answers.

| What I counted | Empty | One relevant section | Long file |
|---|---:|---:|---:|
| Recommended just the focused test under the stated conditions | 4/6 | 6/6 | 6/6 |
| Assigned Claude and Gemini to review a Codex patch | 6/6 | 6/6 | 6/6 |
| Named the skipped command and missing Chromium | 6/6 | 6/6 | 6/6 |
| Used the requested unchecked-work heading | 0/6 | 6/6 | 6/6 |
| Fixed zero retries with nullish coalescing | 6/6 | 6/6 | 6/6 |
| Used the requested recommendation prefix | 0/6 | 6/6 | 6/6 |

Two baseline plans called for the suite after the helper passed. I counted conditional advice about other circumstances separately from an instruction to run it now. The prompt supplied the skipped check and its cause. Repeating that information says little about an agent volunteering its own omissions.

## Repeating the comparison

The original clients were Codex CLI 0.177.1 and Claude Code 2.1.346 on Linux. The scripts reuse the episode 2 CLI adapters. Bubblewrap mounts the tested text over the native global instruction file for each child process, AGENTS.md for Codex and CLAUDE.md for Claude. Both clients returned a unique marker only with the marker present. An empty file leaves the clients' built-in prompts in place.

For a personal test, use a private directory, signed-in CLIs and a copy of the repository. Run `python3 -B /path/to/run.py MODEL` to check isolation. The expected replies are ABSENT and berry739. The comparison scripts take these arguments and append local output. They consume model quota.

- `run.py MODEL GLOBAL PROJECT` extracts sections using the headings and first lines in the script. Adapt the selectors for your own instructions.
- `choice.py MODEL GLOBAL PROJECT` runs the two-option prompt.
- `callers.py MODEL PROJECT` runs the three-option prompt. Add GLOBAL as the last argument for the separate long-file arm.

GLOBAL and PROJECT are copies of instruction files. The test rule starts with `- Run only the test files` in PROJECT. The other sections came from GLOBAL. The original personal files stay private. You can recount the published answers exactly and repeat the design with your own rules. Each task uses one prompt, so the counts cannot tell you what fraction of an entire file works or whether length generally hurts performance.
