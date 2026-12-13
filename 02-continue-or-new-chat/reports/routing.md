# Can a short note preserve a decision missing from the code?

I chose a historical change to the order in which three providers take over when a subscription runs low. The user approved a different order after measuring speed. They wanted a faster role for two interactive jobs and the original role for reviews. The earlier code shared one role across all three jobs.

I rewrote the request to ask for faster fallback while preserving review quality. I left out the provider order, role names and tests. The full history contains 13 messages ending in the user's approval. The short note contains the accepted decision. I selected the note by hand, so this checks whether a model can use it. Finding the decision is a separate test.

## Offline controls

I fixed eight behavioral checks before generating solutions. They cover the default provider, both interactive jobs falling back once and twice, the review role, a blocked review provider and all providers running low. I checked the role passed to the simulated command and the role reported to the caller. The old module passed four of eight. The historical replacement passed all eight.

## Repeat

Use the private directory setup in [the folder picker trial](picker.md) and supply the same fields in `routing-input.json`. With permission to transmit those inputs, `python3 -B picker.py "$RUN_DIR" routing` attempts three calls in order, fresh, full history and note. It will refuse to overwrite the output directory. Record clarification requests separately.

Review all generated code first. The test uses Node's VM, which is not a security sandbox. In isolation, run `node routing.test.cjs "$RUN_DIR" fresh full note` with Node 24. The optional mode `before` checks the starting file and should report failures. The checks use a fake command and consume no model quota.
