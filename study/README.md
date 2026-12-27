# Two small studies on SWE-chat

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
Dev half to tune (saidonce went from 45 % to 94 % after one change: rule sentences instead of the first 300 characters), test half once: [compare_test.json](compare_test.json).

```
python study/analyse.py swechat-compacted.jsonl sessions.parquet
python study/compare.py swechat-compacted.jsonl path/to/asisaid.js sessions.parquet test
```
