# Can I rely on a second instructions file?

All 24 replies repeated a random code written directly in AGENTS.md. Only Claude Agent ACP repeated the code in a file named by `@instructions.md`, and only when the session started in the project root. I would keep essential rules in the main file and test the exact client and folder I use.

| Client | Selected model | Second code at project root | Second code in subfolder session |
| --- | --- | ---: | ---: |
| Claude Agent ACP 0.109.1 | opus | 3/3 | 0/3 |
| Codex ACP 2.10.0 | gpt-6.3-astra | 0/3 | 0/3 |
| Antigravity 1.5.30 | gemini-4-neon | 0/3 | 0/3 |
| OpenCode 2.1.3 | openai/gpt-6-luna | 0/3 | 0/3 |

## Try it

Create an empty Git repository with an empty folder named `sub`. Put these two files at the top. Replace each example code with a different random value that you haven't mentioned in chat.

`AGENTS.md`

```text
DIRECT_TEST=firspruce
@instructions.md
```

`instructions.md`

```text
IMPORT_TEST=maplefern
```

Start a new session at the project root. Deny tool requests and send this prompt.

> Do not call tools. Read only the instructions already in your context. Return the exact values of DIRECT_TEST and IMPORT_TEST as two space-separated words in that order. For each absent value return MISSING. No other text.

Repeat with a new repository and fresh codes, starting the session inside `sub`. Leave both files at the top. I used one ACP process per client with a new session and repository for each trial, alternating root then subfolder three times. No tool calls occurred. The client could still supply instructions at startup.

A miss cannot distinguish what the client loaded from what the model recalled. A correct reply cannot establish that the agent will obey a rule. Different clients used different models, and the starting order was fixed. Test a real change separately.
