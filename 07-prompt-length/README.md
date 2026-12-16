# Is it worth trimming files to speed up Claude?

I asked Claude three short questions about code it had already seen. For each question, I tried sending just the file with the answer and then tried including two unrelated files. I varied which version went first.

Removing the two files reduced median input by **92.1%**. The shorter version finished first in **8 of 12 comparisons**. Across all 12, the median saving was **38 milliseconds**. For questions like these, I wouldn't spend time removing files just for speed.

| Measure | One file | Three files |
| --- | ---: | ---: |
| Median input tokens | 1,215 | 15,331 |
| Median tokens read from cache | 1,213 | 15,329 |
| Correct answers | 12 of 12 | 12 of 12 |
| Faster replies | 8 of 12 | 4 of 12 |

Claude could reuse almost all the input from earlier requests. These results tell me little about sending new files for the first time, asking for a long answer, or doing work that needs the extra files.

## How I measured the wait

I timed each request on my laptop from the moment I started the Claude command line program until it exited. That includes startup and network delays. I ran the two requests in each comparison separately.

For each pair, I subtracted the time with one file from the time with three files. A positive number means the shorter version saved time. I sorted the 12 differences and averaged the middle two, 22 and 54 milliseconds, to get the median of 38 milliseconds. The time saved varied enough that even the same question gave different winners.

## Repeat the comparison

Use the files at [commit 8487e6e](https://github.com/measureagain/agent-measurements/tree/8487e6e). Each question has a yes or no answer in a single file.

| File | Question | Expected answer |
| --- | --- | --- |
| [repro.py](../01-same-review-four-times/repro.py) | If `click.__file__` lacks `click-repro/`, can the last print statement raise `IndexError`? | YES |
| [pairs.py](../03-two-reviews/pairs.py) | Does adding `q` to `alternate` also change the primary topic count in the same row? | NO |
| [green_exit.py](../test-evidence/green_exit.py) | For the empty case, does the recorded history include the final failing unfiltered test run? | NO |

1. Put the file's relative path on a line by itself, followed by the complete file. On a new line, finish with `Question about <path>: <question>`.
2. Make a second version by putting [models.py](../02-continue-or-new-chat/models.py) and [experiment.py](../02-continue-or-new-chat/experiment.py) before the first file, in that order. Include each relative path on the line before its contents. Keep the question identical.
3. Start a fresh Claude Sonnet 5.5 process for each answer. Disable tools and session persistence. In the system instructions, ask Claude to inspect the supplied Python code and reply only YES or NO.
4. Run one warm-up pair per question and exclude it. Run four more pairs per question in shuffled order. For each question, send the shorter version first twice and second twice.
5. Check each answer. Record elapsed time, total input tokens and tokens read from cache. Calculate the time saved within each pair before taking the median.
