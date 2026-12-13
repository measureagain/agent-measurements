# Can a new chat look up what the note left out?

Yes on this task. A new chat with the same short note passed all eight checks when it could search the earlier chat, and also when it could read the repository. It failed with the repository and no note. I ran each condition once per model, so these are single observations.

This continues the [routing trial](routing.md). The task, starting file, request, note and eight checks are unchanged. The note still calls the worker `advice`, the word that led both models astray before.

## Three new conditions

| Condition | What the agent could read |
|---|---|
| Note and earlier chat | The note, the starting file and the 13 earlier messages saved as one Markdown file |
| Note and repository | The note and the repository as it was before the change |
| Repository only | The repository as it was before the change |

Each agent ran with read-only file tools and returned the complete file. Sonnet had file read and search tools. Terra had a read-only shell. I extracted the repository from the commit before the change, without version history. A sandbox emptied the directories holding my current repositories, saved chats and the list of model roles, because all three now contain the accepted answer. I read every tool call afterwards. One agent searched for the role list and found nothing. No call returned content from after the change.

## Results

The first three rows repeat the earlier trial, where the model had no tools.

| Context | Tools | GPT-6.1 Terra | Claude Sonnet 5.5 |
|---|---|---:|---:|
| None | None | Asked a question | Asked a question |
| Note | None | 7/8 | 6/8 |
| Earlier chat in the prompt | None | 8/8 | 8/8 |
| Note and earlier chat on disk | Read-only | 8/8 | 8/8 |
| Note and repository | Read-only | 8/8 | 8/8 |
| Repository only | Read-only | 4/8 | 4/8 |

| Model | Condition | Tool calls | Seconds | Input tokens | Output tokens |
|---|---|---:|---:|---:|---:|
| GPT-6.1 Terra | Note and earlier chat | 2 | 24.81 | 48,264 | 990 |
| GPT-6.1 Terra | Note and repository | 1 | 20.66 | 31,857 | 883 |
| GPT-6.1 Terra | Repository only | 5 | 33.54 | 135,365 | 1,330 |
| Claude Sonnet 5.5 | Note and earlier chat | 1 | 12.01 | 19,680 | 1,732 |
| Claude Sonnet 5.5 | Note and repository | 1 | 14.23 | 18,743 | 1,999 |
| Claude Sonnet 5.5 | Repository only | 7 | 27.14 | 71,388 | 3,462 |

Input counts add every model turn and include cache reads and writes, so a run with more tool calls resends more. The Claude CLI estimated $0.216 across its three calls. Codex reported no price. No retries and no model judges.

## What each agent did

With the earlier chat on disk, Terra searched it for the role and worker names and wrote the correct worker name. Sonnet read the whole file, which is 11,311 characters. For a chat this short, that is the same as putting the history in the prompt. This trial cannot show whether an agent searches a long chat selectively.

With the repository, both agents made one search for the callers of the function. Terra copied the worker name from the caller. Sonnet stopped using the worker name. It chose the role by whether the caller had named a provider, which is how the historically accepted change works.

With the repository and no note, neither agent asked a question. Both had asked when they had no tools. Terra guessed the accepted provider order but invented a faster role for the second provider and left the third unchanged. Sonnet searched the plans for timing notes and then wrote a retry for failed calls, which is a different feature. Both scored the same as the unchanged file. Reading the repository removed the question and replaced it with a confident wrong answer.

## What this changes

The decision has two parts. The provider order and the new role came from a timing measurement and the user's approval. They were recorded in the chat and nowhere in the repository. The worker name was in the repository all along. A note has to carry the first kind. An agent with file access finds the second kind in one search.

Searching the earlier chat cost more input than pasting it. Terra used 48,264 input tokens with the chat on disk and 17,789 with the chat in the prompt, because each tool call resends the conversation so far. The 13 messages are about 3,000 tokens. Lookup can only save input when the earlier chat is much longer than that.

## Limits of the trials so far

- Every cell is one run. Two models agreeing is two observations.
- The request restates what the earlier chat had just approved, so the history condition contains the answer almost word for word. A real follow-up is usually a new task that depends on an old decision.
- I wrote the note knowing the answer, and I wrote `advice` where the code says `usage-advice`. The note introduced that error. A note generated without knowing the checks is untested.
- The replayed histories are 13 and 34 short messages with no tool output. A real long chat carries far more text. None of these trials measures what a long history costs in tokens or in answer quality, which is the main reason to start a new chat.
- The eight checks pass an answer that never names the advice worker. Three of the passing Sonnet answers avoid that name.
- The prompt invited a clarifying question, and a question got no score. In a live chat a good question costs one more turn and may be the best first reply.
- In the folder picker trial I supplied the endpoint and expected behavior, so all three conditions had what they needed.

## Repeat

Extract the repository at the commit before the change into a private directory, with no version history. Add `routing-agentic.json` to the private run directory with `path`, the edited file's path in the repository, and `hidden`, the directories under your home directory that hold later versions or chats about the change. With permission to send the inputs, run one command per model. Each makes three calls and refuses to overwrite a saved trial. Bubblewrap is required.

```sh
python3 -B agentic.py "$RUN_DIR" "$SNAPSHOT" gpt-6.1-terra
python3 -B agentic.py "$RUN_DIR" "$SNAPSHOT" claude-sonnet-5-5
node routing.test.cjs "$RUN_DIR" agentic retrieve repo repo-fresh
node routing.test.cjs "$RUN_DIR" agentic-claude retrieve repo repo-fresh
```

Each saved trial lists the agent's tool calls. Read them before trusting a score, and review generated code before running the checks.

### I did not check

- Whether an agent searches a long earlier chat selectively and still finds the detail.
- A note written by a model that did not know the checks.
- A follow-up task that differs from the one the earlier chat finished.
- Run-to-run variation. Each condition ran once per model.
