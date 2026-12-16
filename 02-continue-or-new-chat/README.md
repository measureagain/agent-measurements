# Should I continue the old chat or start a new one?

[Watch episode 2](https://youtu.be/BghRu3R2WNM) · [All experiments](../README.md)

I run several coding chats at once. Sometimes the new chat repeats work I already settled. Sometimes two chats touch the same file because they are doing different jobs. I used my session logs and git history to tell those cases apart.

I counted two outcomes. A new chat can repeat a request, decision, plan or fix the older chat had already settled. Two chats can also edit the same file within 30 minutes for the same work. A shared file can be a coincidence. In one rewritten example, a chat made a text box resizable while another added keyboard navigation. Both changed the text box code.

[Summary of findings](reports/summary.md) · [Run report](reports/2026-12-11.md) · [Prompts](prompt.md)

Later trials compare finished work with and without the earlier chat: [folder picker](reports/picker.md), [routing decision](reports/routing.md) [routing with lookup](reports/retrieval.md) and [a new task after a long chat](reports/followup.md).

## Run it on another period

Use Node.js 24 and Python 3.12. Pass the local paths to the session catalog parsers, session state, edit log, installed Transformers.js module entry point, and the cached embedding model. The export reads the session history and today's session metadata. It retains timestamped user prompts from the session logs or native transcripts. The source adapters for OpenCode and Gemini provide untimed turns for the retrospective judges when the source was last updated before the end of the period.

Use a fresh directory outside version control for each period. Set its permissions to 700 before running. Set `CLAUDE_USAGE_CHECK` to your local plan-usage checker, or provide a current usage snapshot in the private run directory as described below. Sign into the three provider CLIs. The Gemini runner uses Antigravity and Bubblewrap. It mounts a temporary directory inside the private run in place of the usual Gemini state directory and hides the rest of the user directory. It uses the machine's existing Antigravity sign-in. Each call gets a fresh state directory. The runner disables Codex shell, web, plugins and subagents and rejects tool events. Claude runs with no tools or external tool servers. Do not make the model's working directory a repository. Samples, evidence, inputs, votes, responses, and provider output belong in the private directory. Only publish aggregate counts and paraphrased examples after a privacy scan.

```sh
umask 077
mkdir -m 700 "$RUN_DIR"
node export.mjs "$CATALOG_DIR" "$SESSION_STATE_DIR" "$START" "$END" > "$RUN_DIR/sessions.jsonl"
python3 experiment.py --private "$RUN_DIR" --start "$START" --end "$END" \
  --edits "$EDIT_LOG" --transformers "$TRANSFORMERS_ENTRY" --cache "$MODEL_CACHE" \
  --shared-file "$SHARED_PLAN" --shared-file "$SHARED_INDEX"
XDG_STATE_HOME="$RUN_DIR" "$CLAUDE_USAGE_CHECK"
python3 models.py "$RUN_DIR" judge
python3 models.py "$RUN_DIR" verify
python3 models.py "$RUN_DIR" detect
python3 models.py "$RUN_DIR" score
```

Pass one `--shared-file` for each private repo-relative filename you exclude by rule. Use ISO 8601 dates with offsets. The start is inclusive and the end is exclusive. For Claude, refresh the five-hour and weekly usage snapshot before it expires. It must contain both percentages. If either reaches 90%, pause Claude calls. A GPT-only run cannot supply the three-family consensus. Use `--model` to run one named model and `--max-batches` to bound new calls. The runner keeps successful batches and retries failed batches on the next invocation. The checker can run during judging and append newly available votes on its next pass. Use one runner per phase and model at a time.

## Candidate selection

For each first prompt, compare older chats in the same working directory which began in the preceding 14 days. Use the latest known close timestamp. A close at or before the first prompt excludes the older chat. A missing close on a tracked chat counts as open. Chats with no lifecycle record are excluded as older candidates. The history can lose earlier closes when a chat reopens.

Skip invalid, backfilled and unattributed edit records. Drop generated and dependency paths, test runner output, fixture and snapshot paths, known directories and shared planning files that sessions update by rule. Keep implementation and test-source edits. Current filesystem checks can miss directories deleted before the measurement.

A pair becomes a candidate if it shared a retained file after the new chat began, or if the new first prompt and the older chat's last prompt at that time have cosine similarity of at least 0.34. The embedding model is Xenova/paraphrase-multilingual-MiniLM-L12-v2. The offline run uses CPU FP32, mean pooling and normalization. Git subjects near shared edits corroborate work descriptions. They do not assign the commits to particular chats.

Above 300 candidates, group pairs by edit evidence (shared within 30 minutes, other shared files, no shared files) and cosine band (below 0.34, 0.34 to below 0.42, at least 0.42). Use one draw per nonempty group, assign the remaining slots in proportion to group size with diminishing priority for assigned slots, and sample without replacement with seed 1211. Keep the group size divided by the sample size as the weight. Recall on this sample covers this candidate pool. Low-similarity pairs without logged shared edits can fall outside it.

## Judges and detectors

Three judges read the later history. They label each outcome separately. Each definite vote needs quotes from both chats. The script finds exact substrings in both chats. The fourth model independently checks whether each quote appears in its extracted transcript span. The original judges decide the labels. Two matching verified votes give a label. The report distinguishes raw and verified pairwise agreement and includes full agreement among cases with three votes. A missing label stays unknown.

Detectors receive the new first prompt plus the older chats' titles, last prompts and previously edited files. Opening-line titles are used because saved title changes lack complete timestamps. Embedding alone suggests the highest match at or above 0.42. The file method adds 0.08 if the first prompt names a retained path or an unambiguous basename the older chat already edited. Both use the same threshold. The experiment never uses future file edits to predict. A suggestion to an unlabelled pair stays unclassified.

| Family | Judge | Small detector | Mid detector | Large detector |
|---|---|---|---|---|
| Claude | Opus 4.6 | Haiku 4.5 | Sonnet 5.5 | Opus 5.5 |
| GPT through Codex | GPT-6 Astra | GPT-6.1 Terra | GPT-6.2 Sol | GPT-6.2 Astra |
| Gemini | Orchestrator (Argon) | Gemini 4 Hydrogen (Low) | Gemini 4 Carbon (Medium) | Gemini 4 Neon (High) |

Claude and GPT choices use their low-latency, general-purpose and high-capability tiers. The Gemini tiers use Hydrogen, Carbon and Neon with increasing reasoning effort. The CLI exposes Argon as a separate judge ID. The CLI does not report the orchestrator's internal routing. The judges use different model IDs from the detectors in their family. GPT-6 Sol checks the quotes.

The report gives counts on judged pairs and leaves unclassified hints visible. Each model detector gets one opening per call. Its seconds per decision average the elapsed time of calls that returned a valid decision. Cached-embedding ranking time and the embedding pass are reported separately. CLI-reported costs are estimates where supplied. A subscription call without cost data has unknown per-call cost. Token counts from the CLI are recorded when present.

```sh
python3 experiment.py --self-check
python3 models.py --self-check
node --check export.mjs
node --check embed.mjs
```
