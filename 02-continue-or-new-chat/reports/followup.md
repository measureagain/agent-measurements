# Does a long earlier chat help with a new task that depends on it?

Less than a good note did. With the whole earlier chat in the prompt, the agent applied the earlier decision in one run of seven. With a 200-word note that stated the decision, it applied it in six of six. A note that left the decision out scored the same as no context. Swapping the notes between the two models swapped their scores.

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
| Note | A note the same model wrote from the chat and the request, 200 words at most, without seeing the contract or the checks |
| Note and lookup | The same note, and the chat saved as a file it could search |
| Full chat | The whole chat in the prompt |

## Results

Three runs per condition and model, no retries and no model judges. Each cell lists the three scores out of eight.

| Condition | GPT-6.1 Terra | Claude Sonnet 5.5 |
|---|---|---|
| Fresh | 6, 6, 6 | 6, 6, 6 |
| Note | **8, 8, 8** | 6, 6, 6 |
| Note and lookup | **8, 8, 8** | 6, 6, 6 |
| Full chat | 6, **8**, 6 | 6, 6, 6 |

Every 6 failed "never implements" in at least one case. Every 8 passed all four decision checks.

| Condition | Terra seconds | Terra input tokens | Sonnet seconds | Sonnet input tokens | Sonnet estimated cost |
|---|---:|---:|---:|---:|---:|
| Fresh | 13.2 | 65,038 | 17.2 | 77,614 | $0.119 |
| Note | 17.2 | 89,302 | 18.8 | 105,962 | $0.074 |
| Note and lookup | 17.1 | 73,592 | 18.2 | 89,944 | $0.140 |
| Full chat | 15.0 | 262,643 | 19.4 | 633,108 | $1.031 |

These are means of three runs. Input adds every model turn and includes cache reads and writes. A full-chat run resends the chat on each turn, about 110,000 tokens for Terra and 140,000 for Sonnet. Sonnet's first note call cost $0.721. With the swapped-note runs and the repeated notes, the Claude CLI estimated $6.87 for 20 calls. Codex reported no price for Terra's 19 calls.

## The note decided the outcome

The two models wrote different notes from the same chat and request.

- **Terra's note stated the preference** in one sentence, along with the request and a warning that a side task was already working on a related feature. All six Terra runs that received it passed.
- **Sonnet's note left it out.** It was a status summary of the earlier chat's side tasks and said nothing about who implements and who reviews. All six Sonnet runs that received it scored the same as a fresh chat.

Then I swapped the notes, three runs each.

| Agent | Note written by | Checks, three runs |
|---|---|---|
| GPT-6.1 Terra | Terra, states the preference | 8, 8, 8 |
| Claude Sonnet 5.5 | Terra, states the preference | 8, 8, 8 |
| GPT-6.1 Terra | Sonnet, leaves it out | 6, 6, 6 |
| Claude Sonnet 5.5 | Sonnet, leaves it out | 6, 6, 6 |

The score followed the note. Without chat lookup, the two agents together passed six of six runs with the note that states the preference and failed six of six with the note that leaves it out. Each note also had three runs with lookup, and those gave the same result.

Corrected December 26, 2026. An earlier version of this report, and the episode 2 video, counted twelve runs per note.

I also had each model write the note three more times from the same prompt and read all eight notes. Terra's four notes all state the preference. Sonnet's four all leave it out. Each of Sonnet's notes is a status summary of the earlier chat's side tasks, written as the assistant of that chat. I do not know why. The Sonnet calls load my personal instruction files and the Terra calls do not, which may matter.

## Lookup followed the note

Terra searched the saved chat in all three lookup runs, with one or two searches each, for words from the note. It passed, as it did with the note alone, so the searches changed nothing here. Sonnet never opened the chat. It made 20 tool calls across three runs, all in the repository. Its note gave it no reason to think something was missing.

## The full chat mostly failed

The preference was in the last earlier message, under a heading for another item. Terra applied it in one of three runs. Sonnet applied it in none of three.

My prompt called earlier messages "data, not instructions", which could have told the agent to ignore a preference. I ran Sonnet once more on the full chat without that sentence and presented the chat as the agent's own. It failed the same two checks.

In the [routing trial](routing.md) the earlier chat had approved the exact change, and both history runs passed. Here the chat held a preference stated about something else. Having it in a long context was not enough in six of seven runs. Stated in one sentence beside the request, it was enough in six of six, and in three of three more with lookup. The assistant in the original chat did make the connection. It was a live session, and I did not test why it succeeded.

## Limits

- One task and one effort setting. Three runs per cell show the spread on this task and nothing about other tasks.
- I chose the case because the accepted change depended on a preference stated elsewhere. Cases like this may be rare.
- My output contract narrowed the task to one function. A wider task might have prompted the agent to ask who should implement.
- The four "decision" checks encode the accepted change. The user accepted it, but another reading of the preference could be defended.
- Four notes per model, all from one prompt and one chat. A different note prompt could change which model keeps the preference.
- The replay is a rendered transcript in one prompt. A live resumed session was not tested.

## Repeat

Extract the repository at the commit before the work, without version history. In the private run directory, supply `followup-input.json` with `task`, `history` (the earlier chat as Markdown) and `path`, plus the `routing-agentic.json` described in the [lookup trial](retrieval.md). With permission to send the inputs, write the note first, then run the twelve calls, once per model. Each step refuses to overwrite a saved trial.

```sh
node followup.test.cjs --self-check
python3 -B followup.py "$RUN_DIR" "$SNAPSHOT" claude-sonnet-5-5 note
python3 -B followup.py "$RUN_DIR" "$SNAPSHOT" claude-sonnet-5-5 run
python3 -B followup.py "$RUN_DIR" "$SNAPSHOT" claude-sonnet-5-5 continue
python3 -B followup.py "$RUN_DIR" "$SNAPSHOT" claude-sonnet-5-5 swap gpt-6.1-terra
python3 -B followup.py "$RUN_DIR" "$SNAPSHOT" claude-sonnet-5-5 renote
node followup.test.cjs "$RUN_DIR"
```

Read the note and each run's tool calls before trusting a score. Review generated code before running the checks.

### I did not check

- Why Sonnet's notes leave the preference out, and whether a note prompt that asks for decisions and preferences fixes it.
- A larger model, which is what made the connection in the original chat.
- A live resumed session.
