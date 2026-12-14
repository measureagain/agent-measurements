# Should I run the same AI reviewer twice or switch models?

For this change, a pair with one review from each model covered more topics on average. A topic is something to check. It can be a real bug, a style concern or even an incorrect claim.

| Pair | Combinations | Mean distinct topics | Lowest | Highest |
|---|---:|---:|---:|---:|
| Codex and Codex | 6 | 7.83 | 7 | 8 |
| Sonnet and Sonnet | 6 | 8.50 | 7 | 10 |
| Codex and Sonnet | 16 | 10.625 | 9 | 12 |

These are the eight [reports from episode 1](../01-same-review-four-times/reports/) on [Click PR 3896](https://github.com/pallets/click/pull/3896). All used the [same prompt](../01-same-review-four-times/prompt.md). Codex used gpt-6.2-sol and could run code. All four Sonnet 5.5 reports say the test suite did not run. We cannot separate the effects of tool access and model choice. Each report appears in seven pairs, so the 28 pairs are dependent.

## How to check it

Run `python3 pairs.py` to reproduce [all 28 rows](pairs.csv) with Python's standard library. C1 is codex-1.md, S1 is sonnet-1.md, and so on. Each letter below counts once per pair. The topic assignments are manual judgments carried forward from episode 1. They group related comments and sometimes split a numbered comment across topics.

| Letter | Topic | Letter | Topic |
|---|---|---|---|
| a | New keyword intercepts a custom argument | i | Unrelated documentation edit |
| b | Reserved keys consumed by main | j | Test depends on Python error wording |
| c | False-valued nonempty mapping | k | Pager test coverage |
| d | Duplicate settings | l | Prompt test rewrite |
| e | Guide on color | m | Color parameter docstring |
| f | Conditional expressions in tests | n | Outdated introduction |
| g | Long lines, including the changelog | o | Docstring indentation |
| h | Terminal width example | p | Subcommand coverage |

| Codex | Topics | Sonnet | Topics |
|---|---|---|---|
| C1 | abcdefg | S1 | ijkgl |
| C2 | abcdefg | S2 | bjgiem |
| C3 | abcdefgh | S3 | djign |
| C4 | abefgh | S4 | bdigokp |

C1 and C2 overlap on all seven topics. S1 shares only g with C1 and adds four topics. The mixed pair covers eleven. The mixed pairs did not always win. S2 with S4 covers ten, while C4 with S2 covers nine.

The alternate count gives changelog wording its own letter q in all Sonnet reports and includes j in S4, which discusses the error wording under duplicate keys. Those averages are 7.83, 9.50 and 11.875 in the same order. Other judgment calls remain. For example, S3 also mentions reserved keys within its discussion of duplicate settings.

## Try it on your own patch

Keep one review. Start two new chats on the same revision, one with the same model and one with another model. Give both the same instructions and tools. Cross out issues already in the first review. Verify what remains. Count the changes you would actually make and record how long verification took. Repeat on different patches before choosing a default.
