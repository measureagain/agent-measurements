# Can the search tell when to continue?

I reused saved results and my session logs. I made no new calls to subscription model runners. The three checks below answer different questions.

## Saved model summaries

I found 35 timestamped Claude replies to the same status request in 22 tracked chats. I took the first eligible later follow-up per chat when at least five chats in its folder had already received summaries. That left 16 queries. I froze each chat's record at its last summary, excluded the status requests and their final answers from the other two methods, and combined word search with time since my last message as in the [earlier replay](reverse.md).

| What search saw | First among summarized chats | First in wider search | First five in wider search |
|---|---:|---:|---:|
| Automatically selected excerpts | 5 | 1 | 7 |
| Model summary | 10 | 10 | 13 |
| Full messages at summary time | 9 | 8 | 12 |

The median candidate count rose from 9.5 to 163.5 when I included other previously messaged chats in the same folder. For chats without a saved summary I used their prior messages for the model and full history searches, and current excerpts for the excerpt search. All three methods used only earlier information. These results apply to requests following a summary. I did not randomly assign which conversations received one.

Clipping the Claude replies to the same 965 character ceiling as the excerpts still gave ten first places among the summarized chats. Five queries shared five consecutive words with the source summary. Removing those left 11 queries. Among summarized chats the model summaries and full messages each found five first, and excerpts found three. These counts give little reason to pay for summaries of every conversation yet.

## Can an agent find the right chat?

I sampled ten of 71 first follow-ups after a break of at least 30 minutes, using seed 1211. I hid the source chat and began with parts of the four highest ranked conversations. I searched earlier passages across the eligible chats when needed. I recorded one choice or silence per query before revealing the source. This was a manual trial by the assistant conducting the experiment, with no independent judging.

I suggested six chats. Four matched the original and two did not. I stayed quiet four times. Always taking the first result would have matched five of ten. These ten all have a source by design. A match cannot tell me whether continuing there would give a better result.

## Would suggestions interrupt new work?

I found 104 distinct opening decisions in the saved GPT-6.1 Terra run with the full list of open chats. It suggested continuing 49 times. This is how often it spoke up in this sample. I do not know how many of those 49 suggestions were unwanted.

I inspected four self-contained requests for distinct new capabilities. I treated a new function in the same area as a reason to start fresh unless I found a specific earlier decision or change it needed. Two got suggestions. One connected two ways to order a list. The other connected a new action to another action next to it. The second request used the existing action to describe placement, so someone wanting layout context could reasonably accept that suggestion. These examples are paraphrased. I selected them after inspecting the predictions. They cannot estimate a population rate.

I found a clearer conflict in a separate review request. The detector suggested the chat that prepared the plan for review. The user wanted a different model to verify it. That is a reason to preserve the new chat even when search finds exactly the right material.

The saved detector and my ten-query trial are different procedures. To measure unwanted suggestions, freeze one procedure, record its decision on consecutive real openings without displaying the suggestion, then independently classify which requests needed fresh work. Count unwanted suggestions per fresh request and per opening.

## Repeat privately

Use the same private export as the earlier replay. Pass the exact prefix of the repeated status request in an environment variable. The second command writes private prompts and candidate messages, in rank order, to the private run directory. Read only as much as needed. Record a JSON array of one-based choices, using zero for silence. Score only after recording all choices.

```sh
umask 077
python3 -B historical.py "$RUN_DIR" "$STATUS_PREFIX"
python3 -B historical.py "$RUN_DIR" --blind > "$RUN_DIR/hidden-source.jsonl"
python3 -B historical.py "$RUN_DIR" --blind "$RUN_DIR/masked-picks.json"
```

### I did not check

- Whether continuing improves completed tasks compared with starting fresh or transferring a decision.
- The rate of unwanted suggestions across ordinary openings with independent labels.
