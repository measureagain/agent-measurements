# Measure Again

I'm a developer documenting how I build, test and improve my own AI-assisted coding workflow. Each [Measure Again video](https://www.youtube.com/@MeasureAgain) starts with a decision I had to make. Here you can check the evidence and try the experiment on your own code.

## Which decision are you facing?

| Question | What I found | Watch | Reproduce |
| --- | --- | --- | --- |
| [Can I trust one AI code review?](01-same-review-four-times/README.md) | On one Click patch, 5 of 8 Codex findings and 2 of 12 Claude Sonnet findings appeared in all four runs. | [Episode 1](https://youtu.be/H4Jawtt6P34) | [Replay the bug](01-same-review-four-times/README.md#reproduce-the-finding) |
| [Should I start a new coding chat?](02-continue-or-new-chat/reports/summary.md) | On one task, a fresh chat followed an earlier decision in 6 of 6 runs when the handoff included it. Replaying the long chat worked in 1 of 7. | [Episode 2](https://youtu.be/BghRu3R2WNM) | [Test a handoff](02-continue-or-new-chat/reports/followup.md#repeat) |
| [Should I switch models for a second review?](03-two-reviews/README.md) | On the same Click patch, using both models covered 10.6 distinct topics on average. Two Codex reviews covered 7.8 and two Sonnet reviews covered 8.5. | [Episode 3](https://youtu.be/JaaaZ_69oo0) | [Recount the reviews](03-two-reviews/README.md#how-to-check-it) |
| [Which tests can my agent safely skip?](04-agents-md/README.md) | In the public example, the helper's test passed. Adding the test for code that calls it caught a broken cache key. | [Episode 4](https://youtu.be/9g8dWlK5lZE) | [Run the example](04-agents-md/README.md#try-the-example) |
| [Should I ask for proof that tests passed?](test-evidence/README.md) | Asking raised the number of replies with every exact test command from 2 of 36 to 36 of 36. Both groups described the outcomes correctly. | [Episode 5](https://youtu.be/fkLzdTw23wI) | [Replay six logs](test-evidence/README.md#recount-or-repeat) |
| [Can I split my agent rules into two files?](06-instruction-files/README.md) | All 24 replies recalled the direct code. Only 3 recalled the second code, all in Claude Agent ACP at the project root. | [Episode 6](https://youtu.be/m-8XjzrIumw) | [Try both folders](06-instruction-files/README.md#try-it) |
| [Should I trim files to speed up Claude?](07-prompt-length/README.md) | With mostly cached input, removing two files saved a median of 38 ms in 12 comparisons. | [Episode 7](https://youtu.be/MQjBvssB0mg) | [Repeat the comparison](07-prompt-length/README.md#repeat-the-comparison) |
| [Can I stop after the first test my agent picks?](08-ten-bugs/README.md) | Out of ten bugs, Claude's first picks caught seven and Codex's caught eight. Their first two picks caught eight and ten. Each model chose from three tests per bug. | [Episode 8](https://youtu.be/32yPIrjKilk) | [Recount the results](08-ten-bugs/README.md#recount-the-results) |

## Try one in a minute

From the repository root, run this with Python 3. It uses the saved reviews and makes no model calls.

```sh
python3 03-two-reviews/pairs.py
```

Each row combines two reviews of the same patch. Look at the `count` column for `C1,C2`. Those two Codex reviews covered seven topics. Now find `C1,S1`. Swapping the second review for Sonnet's first one brought the total to eleven. The [topic key](03-two-reviews/README.md#how-to-check-it) shows what each letter means.

More topics mean more claims to check. Some were style suggestions and some were wrong. The reviewers also had different access to tools.

## What you can repeat

The [test selection example](04-agents-md/README.md#try-the-example) and [test reporting checks](test-evidence/README.md#recount-or-repeat) also run without model calls. The chat experiments use private histories. I publish the methods and counts so you can repeat the design with your own sessions. Keep those logs outside the repository. New calls to model providers can use your quota.
