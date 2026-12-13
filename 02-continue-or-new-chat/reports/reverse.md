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

### I did not check

- How often a suggestion would interrupt a genuinely new task.
- Whether continuing would improve the finished work.
- How transcript search or generated summaries compare on this sample.

I assumed: The chat I used is a useful search target. I can switch topics inside a chat or have several chats that would work.
