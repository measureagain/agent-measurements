# Can a short note preserve a decision missing from the code?

I chose a historical change to the order in which three providers take over when a subscription runs low. The user approved a different order after measuring speed. They wanted a faster role for two interactive jobs and the original role for reviews. The earlier code shared one role across all three jobs.

I rewrote the request to ask for faster fallback while preserving review quality. I left out the provider order, role names and tests. The full history contains 13 messages ending in the user's approval. The short note contains the accepted decision. I selected the note by hand, so this checks whether a model can use it. Finding the decision is a separate test.

## Offline controls

I fixed eight behavioral checks before generating solutions. They cover the default provider, both interactive jobs falling back once and twice, the review role, a blocked review provider and all providers running low. I checked the role passed to the simulated command and the role reported to the caller. The old module passed four of eight. The historical replacement passed all eight.

## Results

Both fresh sessions asked for clarification. Both full replays passed. Both notes led to the same wrong worker name. I had preserved the routing decision but omitted the exact identifier the caller sends. The earlier messages contained it six times. The starting module contained no instances.

| Model | Context | Checks | Seconds | Input | Output |
|---|---|---:|---:|---:|---:|
| GPT-6.1 Terra | Fresh | Asked a question | 6.03 | 14,622 | 120 |
| GPT-6.1 Terra | History | 8/8 | 19.35 | 17,789 | 844 |
| GPT-6.1 Terra | Note | 7/8 | 18.63 | 14,659 | 816 |
| Claude Sonnet 5.5 | Fresh | Asked a question | 8.75 | 8,362 | 932 |
| Claude Sonnet 5.5 | History | 8/8 | 12.59 | 12,992 | 1,891 |
| Claude Sonnet 5.5 | Note | 6/8 | 13.60 | 8,423 | 1,956 |

I used Sonnet as the middle Claude tier from the earlier experiment. Input includes cache reads and writes where reported. The Claude CLI estimated $0.145 across three calls. Codex reported no price. Each time covers one command, with no retries or model judges. A question leaves the task unfinished and has no test score.

The note versions both treated the advice worker as `advice`. One missed the role change. The other missed both the order and role change. I replaced just that literal with `usage-advice` in memory and reran the same checks. Both then passed eight of eight. This identifies the immediate bug. It does not show what either model would do with a more precise note.

## Repeat

Use the private directory setup in [the folder picker trial](picker.md) and supply the same fields in `routing-input.json`. With permission to transmit the inputs, run `python3 -B picker.py "$RUN_DIR" routing` for Terra or append `claude` for Sonnet. Each command attempts three calls in order, fresh, full history and note. It refuses to overwrite an existing trial. Claude requires the current usage snapshot described in the README.

The optional mode `before` checks the starting file and should report failures. The checks use a fake command and consume no model quota.

Review generated code before running it. Node's VM is not a security sandbox. Run the following in isolation with Node 24, listing only modes that returned code. The commands report the original failures with a nonzero exit even if the diagnostic edit passes.

```sh
node routing.test.cjs "$RUN_DIR" full note
node routing.test.cjs "$RUN_DIR" claude full note
```

### I did not check

- Whether the models would find the identifier after a follow-up question. The [lookup trial](retrieval.md) covers access to the caller.
- Whether live resumed chats perform like these replays of prior messages.
