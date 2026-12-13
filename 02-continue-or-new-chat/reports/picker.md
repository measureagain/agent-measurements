# Does more history help finish a folder picker?

All three versions passed the same Firefox checks on the first attempt. For this one self-contained UI change, I found no benefit from sending the earlier conversation.

I replayed a request to add a folder picker to an existing form. I chose a task with a known earlier chat about the same UI. Each run got the historical component, the same user request and a specification I added for the picker endpoint and expected behavior. That specification may have supplied information a new chat would otherwise have had to find.

| Context in run order | Seconds | Input tokens | Cached input | Output tokens | Firefox |
|---|---:|---:|---:|---:|---|
| Short note | 12.60 | 14,379 | 0 | 496 | Pass |
| Earlier conversation | 14.40 | 16,596 | 0 | 574 | Pass |
| Fresh | 13.25 | 14,349 | 13,568 | 516 | Pass |

Each run used GPT-6.1 Terra through Codex with low reasoning effort and no tools. The earlier conversation was a replay of 34 prior messages, not a live resume. The note preserved the layout decision and browser preference. I wrote it manually. Time covers the model command only. I excluded note preparation, search and tests. One measurement per condition and unequal cache hits make the timing inconclusive. The runner did not report a price.

I bundled the returned TSX and mounted it with React in headless Firefox. I substituted native controls for the app's UI components and simulated the folder service. I checked the initial folder, a manually entered path with special characters, the POST request, cancellation, HTTP and network errors, selection, no premature chat creation, and the chosen provider and folder on explicit creation.

## Repeat

Use a fresh private run directory as in the README with an empty `runner` subdirectory. Supply `picker-input.json` with the original function in `code`, request in `task`, a short `note`, and up to 34 prior messages in `history`. Keep all inputs and outputs private.

With permission to send those inputs, run `python3 -B picker.py "$RUN_DIR"` once. This makes three subscription calls and refuses to overwrite a trial. Review the returned code before executing it. From an isolated project with React, React DOM, Rolldown and Playwright Firefox installed, run `node "$EXPERIMENT/picker.test.cjs" "$RUN_DIR"` to check the saved code without further calls.

### I did not check

- The real operating system dialog, integration with the application or a live resumed chat.
- Whether the result holds for a task where a past decision is missing from the current code and instructions.
