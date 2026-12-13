# Should an agent say anything when a chat opens?

I replayed 16 real openings. I chose to stay quiet ten times, suggest carrying a note into a fresh chat five times and continue in an older chat once. That would have meant six interruptions in this sample. I found one clear unnecessary interruption. The other five lack independent verdicts.

## What changed my mind

In a rewritten example, the new request asked for an explanation of a software warning. Search put the exact warning first. I suggested bringing over context. When I checked the previous exchange in full, I saw that the user explicitly wanted a separate explanation from another provider. The new request already contained the warning. I should have stayed quiet.

In another case, the user wanted a link from a task to the chat that produced it. Searching for the original request to build the task list found the relevant chat at position 39. I suggested continuing there. The new chat also completed the change. I cannot tell which would have finished sooner.

For a question about unexpected provider use, I suggested a fresh investigation with context about an earlier routing choice. Later the user asked why that choice had been made. That supports the relevance of the topic. It leaves open whether the passage I found would have answered the question.

## How I checked

I excluded all 176 openings in the earlier detector batches. I required an older chat in the saved opening context, at least four words and at most 600 characters. I filtered common automated prefixes and sampled up to 16 openings without replacement using seed 1213. One automated handoff still passed. This excludes many long requests and does not represent all traffic. Earlier follow-up experiments may have included later messages from these chats.

The baseline ranked all earlier tracked chats in the same folder, including closed ones, by word matches in user messages and timed replies combined with recency. I inspected short previews and searched for relevant phrases across the pool. Three of my six suggestions used the first result. This measures agreement with search. It cannot tell us which choice was better.

I recorded my choices before looking at later replies. I selected a source for each note but did not deliver the note or rerun the work. This was a manual investigation in one assistant session. The other evidence consists of actual requests and later outcomes. I did not count the assistant's own recommendations as independent labels.

## Repeat privately

Run these commands alongside the earlier scripts using the saved private directory. The previews contain private text. Pass a search expression and one or more opening numbers to inspect matches across all ranks.

```sh
python3 -B three_way.py "$RUN_DIR"
python3 -B three_way.py "$RUN_DIR" top
python3 -B three_way.py "$RUN_DIR" "$PATTERN" "$NUMBER"
```

Record a JSON array in the private directory as `three-way-decisions.json`. Use one string per opening, either `fresh`, `note N` or `continue N`, with N the one-based rank. Run `counts` in place of `top` to validate choices and count suggestions. Only then use `after` to review subsequent messages.

### I did not check

- Which option produced better completed work on the same task.
- The proportion of unwanted suggestions on independently labeled ordinary openings.
