# What the experiment found, in order

Written December 13, 2026. Each section links the report with the method, the numbers and the limits. Every count comes from my own session logs and git history over three weeks. Most samples are small and several were picked because I already knew something about them.

## 1. A shared file or similar wording is a weak signal

[Report](2026-12-11.md)

- 574 pairs of chats touched the same path within 30 minutes. 457 remained after I dropped generated files, test output and shared planning files.
- I sampled 300 candidate pairs. Judges from three model families resolved both questions on 86 of them and confirmed two cases of overlapping edits and no repeat of settled work.
- Matching on wording suggested continuing an older chat for 161 of 176 openings. One suggestion was a confirmed overlap and 12 were confirmed wrong.
- On six selected openings, GPT-6.1 Terra picked the right older chat on both known overlaps and said to start fresh on all four known wrong matches.
- Sending the model only three candidates cut input by about 88% and lost one of the two right answers. The right chat was sixth.

## 2. Search finds the chat I came back to less than half the time

[Report](reverse.md)

- I treated 679 real follow-ups as new openings and asked local search to find the chat they came from, among a median of 147 chats.
- After a break of 30 minutes or more, 117 follow-ups: the most recent chat was right 16 times. Word matches plus recency were right 40 times. Searching my messages and the assistant's replies as one record was right 51 times and had the chat in the first five 90 times.
- File paths made the first guess worse. Short extracted summaries used about 97% less text and were right 38 times.
- Search itself is fast. A full local query took a median of 227 ms after startup.

## 3. Model-written summaries search about as well as full messages

[Report](historical.md)

- On 16 follow-ups after a saved status summary, the model summary ranked the right chat first 10 times, full messages 9 and extracted excerpts 5.
- Reading search results myself on ten hidden cases, I suggested six chats and four were right. Taking the first result every time would have been right five times.
- A saved detector suggested continuing on 49 of 104 openings. I do not know how many of those were wanted.

## 4. Most openings should get no suggestion

[Report](three-way.md)

- On 16 ordinary openings I chose silence ten times, a note carried into a new chat five times and continuing once.
- One of the six suggestions was clearly unnecessary. The user wanted a second opinion from another provider, so finding the right chat was a reason to stay away from it.

## 5. If the code and the request hold everything, history adds nothing

[Report](picker.md)

- A folder picker for an existing form passed the same browser checks with no context, a short note and 34 earlier messages. One run each, GPT-6.1 Terra.

## 6. A decision missing from the code has to come from somewhere

[Reports](routing.md) and [lookup](retrieval.md)

- The task changed which provider takes over when a subscription runs low. The order had been decided in a chat after a timing measurement and was nowhere in the code.
- With no context and no tools, both Terra and Sonnet asked a question. With the 13 earlier messages they passed 8 of 8.
- With my hand-written note they scored 7 and 6 of 8. My note called a worker by the wrong name and both models copied it.
- With the same note and read access to the repository, or to the saved chat, both passed 8 of 8. One search for the callers fixed the name.
- With the repository and no note, both scored 4 of 8, the same as the unchanged file. Neither asked a question. Each wrote a confident wrong change.

## 7. A decision buried in a long chat is mostly not used

[Report](followup.md)

- A real chat with 217,549 tokens of live context ended with a message that held a new feature request and, under another heading, the preference that one provider reviews and never implements. The accepted change applied that preference.
- I gave the request to new agents under four conditions, three runs each, on Terra and Sonnet.
- With the whole chat in the prompt, the agent applied the preference in one run of seven.
- Terra wrote a 200-word note that stated the preference. All six Terra runs that received it passed.
- Sonnet wrote a note that left it out. All six Sonnet runs that received it scored the same as a new chat with nothing.
- Swapping the notes swapped the scores. Without chat lookup, the two models together passed 6 of 6 runs with Terra's note and failed 6 of 6 with Sonnet's.
- Asked three more times, Terra stated the preference in every note and Sonnet left it out of every note, four of four each.
- Sonnet never opened the saved chat, because its note gave no hint that something was missing.
- The whole chat used four to eight times the input tokens of a new chat. On Sonnet it cost about $1.03 a run against $0.12.

## What I conclude so far

1. Continue the old chat when the new request repeats or adjusts what that chat just decided. That is the one condition where history passed every time.
2. Start fresh when the code and the request hold everything needed.
3. For everything in between, a short note that states the relevant decision in a sentence did better than the whole chat and cost far less.
4. The note is the weak point. A note that drops the decision gives the same result as no note, and nothing warns the new chat.
5. Repository access finds names and callers. It does not find a decision that was only spoken, and it makes the agent stop asking.
6. Finding the right older chat is still unreliable. The best local search put it first in 51 of 117 cases.

## What is not established

- How often a real opening depends on an earlier decision. The two tasks that showed an effect were chosen because they do.
- Whether a live resumed chat behaves like a replayed transcript.
- Whether a larger model uses a buried decision more often.
- Why one model's notes keep the preference and the other's drop it, and whether a different note prompt changes that.
- How often a suggestion would interrupt new work, on independently labeled openings.
