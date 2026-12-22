# Would I trust the first test a coding agent picks?

I gave Claude Sonnet 5.5 and Codex GPT-6 Astra the same three choices for each of ten bugs I had fixed. I ran the tests myself. Both models picked a passing test first for two bugs involving saved data. One app view lost command start times on restart. A later review stopped when it read a damaged transcript.

I now check what happens when the app reads saved data again.

| How many tests I take in order | Claude caught | Codex caught |
| --- | ---: | ---: |
| First only | 7/10 | 8/10 |
| First two | 8/10 | 10/10 |
| All three | 10/10 | 10/10 |

## Recount the results

The numbers below give the position of the one failing check in each ranking. Count the ones for first picks. Count the ones and twos for the first two picks.

| Bug | Claude | Codex |
| --- | ---: | ---: |
| 1. Command times missing after restart | 3 | 2 |
| 2. Usage rate rounded too early | 1 | 1 |
| 3. Old allowance persisted after a plan change | 1 | 1 |
| 4. File manager failed to resolve a relative link | 1 | 1 |
| 5. Polling failed when nothing changed | 1 | 1 |
| 6. A detached command appeared to have stopped | 2 | 1 |
| 7. A different chat's job appeared to be running here | 1 | 1 |
| 8. A usage limit caused a pending request to disappear | 1 | 1 |
| 9. A truncated transcript stopped a review | 3 | 2 |
| 10. A failed save interrupted a provider switch | 1 | 1 |

## Repeat on your own project

1. Pick a bug you have fixed. Describe the change without revealing the failure. For example, a chat app now shows how long a command has been running.
2. Choose three checks. For the chat I used live status, restoring saved items after restart, and grouping text around tool calls. Keep their order identical for both models.
3. Start a fresh session per bug and model with tools off. Give it only the summary and the three descriptions. Ask it to rank the tests by which it would run first to catch a regression. Record one ranking before revealing any results.
4. Run each check separately on the parent of the fix and on the fix. Keep the regression test file identical across both revisions. Verify the failure reason. In these ten cases exactly one check per bug failed before the fix and all 30 passed after it.
5. Score the position of each failing check. A passing check on the broken version means that check missed the bug.

I selected the bugs and wrote the options knowing the fixes. Only the restart test already existed unchanged. I added or changed the other nine failing checks with their fixes. This measures selection from a shortlist. It cannot tell us whether either model would have found or written those tests on its own. One ranking per case cannot establish a general winner.

The source project is private. The table lets you verify the counts. Repeating the method on another project tests how well the result carries over.
