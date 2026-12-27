# Three small studies on SWE-chat

Rules fixed first in [PROTOCOL.md](PROTOCOL.md). Data: 6,749 raw transcripts over 1 MB of SWE-chat (arXiv 2604.20779, ODC-BY); 1,384 hold a Claude Code compaction summary. The data is not in this repo.

## 1. Do people say it again after the summary lost it? NO-GO
168 users, 946 compactions, 2,903 wishes. Result file: [result.json](result.json).

| Difference, lost minus kept, same distance | Points | 95 % interval |
|---|---|---|
| said again after the compaction | 4.8 | 0.2 to 10.2 |
| placebo: said before, too | 7.8 | 2.0 to 14.4 |
| main minus placebo | -3.0 | -6.6 to 0.1 |

The third condition of the protocol fails, so the loss is not shown to make people repeat themselves.

Described only: share of wishes missing from the summary, by how many compactions the chat has had: 55 % at the first, 66 % at the second, 73 % at the third, 77 % from the fourth on. Chats that reach a fourth compaction may differ from the others.

## 2. How much does a note bring back?
Dev half to tune (saidonce went from 45 % to 94 % after one change: rule sentences instead of the first 300 characters), test half once: [compare_test_v1.json](compare_test_v1.json).

While proving the tool we found that 0.1.0 cut long sentences before the rule, and that the measure looked only at sentence beginnings. After both repairs, written down before the run, the test half was run a second time: 96.8 % for saidonce, 54.4 % for asisaid, 42.0 % for the newest messages ([compare_test.json](compare_test.json)).

## 3. Does a standing rule survive a second compaction? GATE NOT PASSED, a hint only
The rules were fixed before any judging ([PROTOCOL.md](PROTOCOL.md), fourth question). From 450 wishes, 65 were standing rules; at most 2 per person leaves 50 rules of 33 people. Result file: [judge.json](judge.json).

| Judge | In summary 1 | In summary 2 | Fall, 95 % interval in points |
|---|---|---|---|
| Sonnet 5.6 | 94 % | 58 % | 20 to 52 |
| Haiku 5.5 | 96 % | 70 % | 11 to 43 |

Both judges see a fall, and they agree on 87 % of the answers. The gate asked for 40 people and there are 33, so it is not passed, and nothing more is tried on this data. Counting words instead of meaning ([survive.json](survive.json)) makes the fall look far larger, 47 % to 2 %, because summaries reword. Open: new chats, labels by people, and rules that were rightly dropped because the work had moved on.

```
python study/analyse.py swechat-compacted.jsonl sessions.parquet
python study/compare.py swechat-compacted.jsonl path/to/asisaid.js sessions.parquet test
python study/survive.py swechat-compacted.jsonl sessions.parquet
python study/judge.py swechat-compacted.jsonl sessions.parquet OUT_DIR
```
