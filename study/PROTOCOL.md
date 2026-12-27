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
