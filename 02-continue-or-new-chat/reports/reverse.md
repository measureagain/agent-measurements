# Can search find the conversation I came back to?

I took 679 follow-ups from 159 chats and pretended each was a new opening. I hid the chat ID and asked search to find it. The median search covered 147 chats. All previously messaged, tracked chats in the same folder were eligible, including closed chats. I used only user messages sent strictly before each query for the search records. No paid model calls.

## Results

Each cell counts cases where the original chat came first. A break means at least 30 minutes since my previous message in that chat.

| Search | All 679 | After a break, 117 | First qualifying break per chat, 71 |
|---|---:|---:|---:|
| Most recently messaged | 271 | 16 | 7 |
| Meaning of last message | 125 | 10 | 7 |
| Word matches across earlier messages | 162 | 32 | 14 |
| Timing and words | 288 | 40 | 16 |
| All three | 309 | 42 | 21 |

After a break, timing and words found the chat in the first three results 65 times. All three signals did so 64 times. Across all follow-ups, recency alone placed the chat in the first three more often than the combined search did, 475 versus 445. These are measurements of rank. The search considered every eligible chat.

I also checked a rule after seeing the results. What if I only suggest a chat when word search and recency agree on first place? They agreed 122 times and got 92 right. Restricting the check to the first qualifying follow-up per chat left 17 suggestions and only six correct. Long conversations get many chances to count. I would test this again on a later week before trusting it.

## How to repeat

From the experiment directory, use the private export and manifest described in the README. The first command uses no model. The second includes the cached local model and appends timing and zero provider cost to the private call log.

```sh
python3 reverse.py "$RUN_DIR"
python3 reverse.py "$RUN_DIR" "$TRANSFORMERS_ENTRY" "$MODEL_CACHE"
```

The November 23 to December 11 export contained 1,295 follow-ups in the measurement period. Prefix filters removed 262 likely templates, commands or quoted replies. I excluded another 235 with fewer than five words or exact earlier matches after normalizing case and spaces. Another 119 failed the minimum of five eligible chats including the source. These filters can miss generated messages and keep some vague requests.

I used BM25 on earlier user messages, cosine similarity between the first 300 characters of the query and each last user message using the multilingual MiniLM model, and time of last user message. I summed 1 / (10 + zero-based rank) across the selected methods. Ties use sorted chat IDs. Local embeddings are independent of other messages. The script computes them in batches before the replay.

## Do edited files and earlier replies help?

I replayed the same messages without embeddings. I ranked chats by my earlier messages and when I last wrote to each chat. Then I added word matches in the paths of files the chat edited, the assistant's earlier replies, or both. Every search considered the same chats.

| Signals | First of all results, 679 queries | First after a break, 117 queries | Among first five after a break, 117 queries |
|---|---:|---:|---:|
| My words and timing | 288 | 40 | 77 |
| Add file paths | 228 | 31 | 74 |
| Add replies | 284 | 40 | 86 |
| Add both | 246 | 38 | 81 |

After a break, adding replies fixed ten first choices and spoiled ten others. It brought the source into the first five for 20 messages and pushed it out for 11. Counting only the first break per chat, the first five contained the source 46 times out of 71, up from 41. Across all 679 queries this count fell from 525 to 506. Five is a reporting point. The script never stops at five.

I also tried measuring time since the last message or edit by anyone. With reply text included, that found the source first 41 times after a break. In a separate check I moved exact filename matches ahead of the original results. Only 12 of the 117 messages matched any previously edited filename. First choices fell from 40 to 39 across the 117.

To repeat without model calls, run the command below with the same private export and edit log.

```sh
python3 -B reverse.py "$RUN_DIR" --edits "$EDIT_LOG"
```

I used only timestamped replies and earlier edits, allowing an extra second for edits logged with whole-second timestamps. I reused the original edit exclusions and counted each relative path once per chat. Among the 117 delayed messages, the original chat had eligible file history for 80 and timed replies for 92. Each added field uses BM25 and the same reciprocal rank formula. Equal scores share rank within that field. Missing or unmatched fields give no vote. I tried the filename rule after seeing the path results. These comparisons reuse the same sample.

## Does a short summary help search?

I tested a summary made by copying excerpts. The script keeps up to 160 characters each from the first and latest requests, the latest reply and the latest sentences with English words suggesting completed work, a decision or unfinished work. It removes identical excerpts. A new message updates only its own chat. A sentence can mention a decision without recording one. No model wrote or checked the summaries.

I also tried grouping my messages and the assistant's timed replies in one searchable record per chat. Previously I ranked them separately and combined their ranks. Both the summary and the full record use the same word search and time of my last message. After comparing those results I tried combining their rankings with the same reciprocal rank formula.

| Search | First, 679 queries | First after a break, 117 queries | Among first five after a break, 117 queries |
|---|---:|---:|---:|
| My messages only | 288 | 40 | 77 |
| Summary | 323 | 38 | 79 |
| Full record | 365 | 51 | 90 |
| Combined rankings | 384 | 46 | 91 |

After a break, replacing the full record with the summary corrected ten first choices and spoiled 23. For the first qualifying break per chat, the summary found 19 of 71 first, compared with 22 for the full record and 22 for the combined rankings. Counting the first qualifying follow-up per chat regardless of delay gave a different result. The summary found 67 of 159 first, the full record 52 and the combination 68. These are repeated comparisons on the same history.

Across 586 chats the final excerpts occupied 197,090 characters compared with 5,911,488 characters processed through the replay. That measures text length. It does not measure index size. The 6,982 in-memory summary updates took a median of 0.04 ms each and 95% took at most 0.39 ms.

Ranking the summary records took a median of 0.61 ms per query, compared with 1.33 ms for the full records. The 95th percentiles were 3.25 and 5.70 ms. I alternated their order. Both searches used word counts updated as messages arrived. Neither reread transcripts at query time. These timings exclude loading, choosing eligible chats, preparing the query and recency order, and any later investigation.

To repeat, use the same command with `--edits` above. The summary and full record comparisons use timed messages only. The file log is for the separate edit checks.

### I did not check

- How often a suggestion would interrupt a genuinely new task.
- Whether continuing would improve the finished work.
- How search over individual passages or model-written summaries compare on this sample.

I assumed: The chat I used is a useful search target. I can switch topics inside a chat or have several chats that would work.
