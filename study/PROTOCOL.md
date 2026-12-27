# Do people repeat themselves after a compaction? Rules fixed before any result

Written on 2026-12-27, before a single outcome was computed. At this point only the number of sessions with a compaction was known
(about 21 % of transcripts over 1 MB).

## Data
SWE-chat (arXiv 2604.20779), official copy, terms accepted by the owner. Raw transcripts over 1 MB, both transcript folders, all sessions that
contain a Claude Code compaction summary. A user is the commit author, `user_id` in `sessions.parquet`; where it is empty (31 % of sessions) the repository stands in, so no session counts as its own person. Copies of one message in several sessions count once.

## Unit and measure
- A wish: a user message of 6 or more words, with an instruction word (English list of `kept_words.py` plus stop, avoid, make sure, from now on, instead), among the 25 messages before a compaction.
- Lost: under half of its 4-word runs stand in the summary.
- Said again: one of the next 15 user messages holds at least half of its content words (3 letters or more, no stop words). The wish needs 6 content words. The compaction needs 5 later messages.

## Main test
Rate of "said again", lost minus kept, inside the same distance band (0 to 4, 5 to 11, 12 to 24 messages before the compaction). Interval: 2,000 bootstrap draws over users.

**GO** only if all three hold:
1. at least 100 users and 300 compactions enter the test;
2. the 95 % interval of the main test is above zero;
3. the same difference on a placebo is smaller, with an interval of (main minus placebo) above zero. Placebo: the same wishes, "said again" looked for in the 15 messages that came just BEFORE the wish.
   (Lost wishes may simply be wishes people repeat anyway; only a rise after the compaction counts.)

**NO-GO** otherwise. No second definition is tried on this data to rescue it. Any later analysis is marked exploratory.

## Second question, described only
Loss by number of compactions passed (1, 2, 3, 4 or more): share of wishes whose words are still in the latest summary.

## Third question, the tool (exploratory until the test half)
Which share of the rule sentences that a summary lost comes back in the note? Arms: summary alone, saidonce, asisaid 0.3.1 (its own code), newest messages in the same space.
Users are split in two by a hash. saidonce may be changed while looking at the dev half only. The test half is run once, after the last change, and that result is the one reported.
The measure is ours, so it can favour us: it asks for the same words, and asisaid also reminds on every turn, which is not measured here.

## Fourth question: does a standing rule survive a second compaction? (new question, written after the no-go above and before any judging)
Why: the first study counted words. Followed over compactions, the same 677 wishes stand in summary 1 in 47 % of cases and in summary 2 in 2 % (`survive.py`). A reworded rule, or a finished one-time task that a summary may rightly drop, would look the same. So meaning is judged here.
- Wishes said before the first compaction, in chats with 2 or more compactions, 30 to 600 characters. Claude Sonnet 5.6 marks each as a standing rule (holds for the rest of the chat) or not, without seeing a summary. At most 2 standing rules per user, drawn at random.
- For each rule and each of summary 1 and summary 2, one separate call: does the summary still tell a reader to follow this rule? yes, partly, no. The judge is not told which summary it reads. Judges: Sonnet 5.6 (main) and Haiku 5.5 (second opinion). Kept means yes or partly, the reading that is kind to the summary.
- Worth going on when: at least 40 users, the fall from summary 1 to 2 has a 95 % interval (users drawn again) above zero, and both judges agree on that.
- Exploratory: the data was seen before. A paper would need a fresh confirmation, for example the transcripts under 1 MB or a later release, plus human labels for a part.

## Amendment to the tool comparison (2026-12-27, written before the test half is run again)
While proving what the tool returns we found two faults in saidonce 0.1.0 and one in our measure. The tool cut a sentence after 300 characters even when the rule came later. The measure looked only at the first 250 characters of a sentence, so it could not see this, and it scored the wrong part.
- New measure: the words around the first rule word of the sentence, from 40 characters before it to 80 after it. Everything else stays: same halves, same people, same arms.
- On the dev half, saidonce 0.1.0 gets 86.5 % per person under the new measure and the repaired version 94.2 %. For the 188 rules that stand after character 300: 6 % against 86 %.
- The test half is run once more, for all arms, with the repaired tool. The old result stays in `compare_test_v1.json`.
