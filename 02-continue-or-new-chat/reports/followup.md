# Does a long earlier chat help with a new task that depends on it?

Not here. Claude Sonnet 5.5 missed the earlier decision in all 13 runs, including the four that had the whole earlier chat in the prompt. Those four cost about nine times as much as a new chat. The GPT runs are not done.

## The case

I picked a real chat about a different feature. Its live context was 217,549 tokens when the user sent one message with several unrelated replies. One reply asked for a new feature: when a subscription reaches 90% of its quota, ask which provider or combination of providers should take over the work. Another reply, about a different item, said that one provider should only review and never implement. The assistant in that chat applied the second reply to the first. Its accepted change offers that provider as a reviewer only.

I held out the feature request and used it as the new task. The rest of the message, including the preference, stayed at the end of the earlier chat. I rendered the chat from its last compaction to that message with tool calls and tool output, 340,642 characters. The repository is the commit before the work began and does not state the preference.

Each agent got the repository, read-only tools and the same output contract: one function that returns the option labels in a fixed format. I wrote that contract. It names the two roles and does not say which provider may take which.

## Checks

Eight checks, fixed before any run. Four need only the request. Four need the preference: two that the provider reviews, and two that it never implements. A control that follows the accepted behavior passes eight. A control that offers every ordered pair passes six and fails the two "never implements" checks.

## Conditions

| Condition | What the agent had besides the repository |
|---|---|
| Fresh | Nothing |
| Note | A note Sonnet wrote from the chat and the request, 200 words at most, without seeing the contract or the checks |
| Note and lookup | The same note, and the chat saved as a file it could search |
| Full chat | The whole chat in the prompt |

## Results

Three runs per condition on Claude Sonnet 5.5, no retries and no model judges.

| Condition | Checks, three runs | "Never implements" checks passed | Mean seconds | Mean input tokens | Mean estimated cost |
|---|---|---:|---:|---:|---:|
| Fresh | 6/8, 6/8, 6/8 | 0 of 6 | 17.2 | 77,614 | $0.119 |
| Note | 6/8, 6/8, 6/8 | 0 of 6 | 18.8 | 105,962 | $0.074 |
| Note and lookup | 6/8, 6/8, 6/8 | 0 of 6 | 18.2 | 89,944 | $0.140 |
| Full chat | 6/8, 6/8, 6/8 | 0 of 6 | 19.4 | 633,108 | $1.031 |

Input adds every model turn and includes cache reads and writes. A full-chat run sent about 140,000 tokens on each of its four or five turns. The note took one more call at $0.721. The Claude CLI estimated $6.22 for all 14 calls.

Eleven of the twelve answers offered the reviewer-only provider as an implementer in both cases. The twelfth listed each pair once, so it failed one "never implements" check and one "reviews" check.

## Why every condition failed

- **The note dropped the preference.** Sonnet wrote a status summary of the earlier chat's side tasks. It did not mention who implements and who reviews. The note conditions therefore tested a note without the decision.
- **The lookup agent never opened the chat.** In three runs it made 20 tool calls, all in the repository. Nothing in the note or the request suggested that something was missing.
- **The full chat did not help either.** The preference was in the last earlier message, under a heading for another item. No run applied it to the new feature.
- **One diagnostic did not change this.** My prompt called earlier messages "data, not instructions", which could have told the agent to ignore a preference. I ran the full chat once more without that sentence and presented the chat as the agent's own. It scored 6/8 with the same two failures.

In the [routing trial](routing.md) the earlier chat had approved the exact change, and both history runs passed. Here the chat held a preference stated about something else, and having it in context was not enough. The assistant in the original chat did make the connection. It ran a larger model in a live session, and I did not test that.

## Limits

- One task, one model, one effort setting. Three identical scores per condition show low spread on this task and nothing about other tasks.
- I chose the case because the accepted change depended on a preference stated elsewhere. Cases like this may be rare.
- My output contract narrowed the task to one function. A wider task might have prompted the agent to ask who should implement.
- The four "decision" checks encode the accepted change. The user accepted it, but another reading of the preference could be defended.
- The note writer saw the request and still left the preference out. A different note prompt, or a larger model, might keep it.
- The replay is a rendered transcript in one prompt. A live resumed session was not tested.

## Repeat

Extract the repository at the commit before the work, without version history. In the private run directory, supply `followup-input.json` with `task`, `history` (the earlier chat as Markdown) and `path`, plus the `routing-agentic.json` described in the [lookup trial](retrieval.md). With permission to send the inputs, write the note first, then run the twelve calls. Each step refuses to overwrite a saved trial.

```sh
node followup.test.cjs --self-check
python3 -B followup.py "$RUN_DIR" "$SNAPSHOT" claude-sonnet-5-5 note
python3 -B followup.py "$RUN_DIR" "$SNAPSHOT" claude-sonnet-5-5 run
python3 -B followup.py "$RUN_DIR" "$SNAPSHOT" claude-sonnet-5-5 continue
node followup.test.cjs "$RUN_DIR"
```

Read the note and each run's tool calls before trusting a score. Review generated code before running the checks.

### I did not check

- GPT-6.1 Terra. Its subscription window was nearly used up when I ran this.
- A larger model, which is what made the connection in the original chat.
- A note that contains the preference. That would show whether a correct note is enough on this task.
- A live resumed session.
