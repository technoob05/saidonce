# STATE

## Now
2026-12-27: tool, tests, README, short film and draft posts are ready. Repo technoob05/saidonce is private until Minh has looked at the page.
Study: rules fixed in `study/PROTOCOL.md`; no outcome has been computed.

## Next steps
1. Data: the extract (1,384 compacted sessions, 100,004,514 bytes) sits in the Chrome cache `saidonce-extract` of huggingface.co, not on disk. Chrome did not save the download.
   Reconnect the Claude extension, or run `hf auth login`, then put it at `study/data/swechat-compacted.jsonl`.
2. `study/analyse.py` once, then `study/compare.py` on `dev`, last change to the tool, `test` once.
3. After Minh's yes: make the repo public, then each post with its own yes.

## Decisions ledger
- 2026-12-27 Minh: build the open-source tool, a post or short film with it, and test the paper idea on SWE-chat (terms accepted).
- 2026-12-27: the open mirror cfahlgren1/SWE-chat was not used; it is an older copy (205 repositories against 707) and the protocol names the official one.
