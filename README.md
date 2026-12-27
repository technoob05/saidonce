<img src="assets/banner.svg" alt="A press squeezes a chat into a summary. A parrot gives the robot back the words that were lost: never push to main" width="100%">

[![tests](https://github.com/technoob05/saidonce/actions/workflows/tests.yml/badge.svg)](https://github.com/technoob05/saidonce/actions/workflows/tests.yml) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3d7edb) ![No packages](https://img.shields.io/badge/packages-none-2fa66a) ![MIT](https://img.shields.io/badge/license-MIT-ffc93c)

[Install](#install) · [See what you lost](#see-what-your-summaries-lost) · [How it works](#how-it-works) · [What we checked](#what-we-checked) · [Limits](#limits)

**When Claude Code compacts a long chat, some of the things you said are not in the summary. saidonce finds those messages and gives them back to Claude, in your own words.**

<img src="assets/demo.gif" alt="You say never push to main. The chat is compacted, the rule falls out of the press, and the parrot brings it back" width="800">

<img src="assets/steps.svg" alt="Three steps: you say it once, the chat is compacted and the rule is lost, the hook repeats it" width="100%">

## Install

In Claude Code:

```
/plugin marketplace add technoob05/saidonce
/plugin install saidonce@saidonce
```

Nothing else to do. The hook runs after each compaction and stays silent when nothing was lost. It needs `python3` on your path.

## See what your summaries lost

This only reads the chats that Claude Code keeps on your computer. No install needed:

```
uvx --from git+https://github.com/technoob05/saidonce saidonce
```

<img src="assets/report.svg" alt="Example report with made-up data" width="820">

| Command | What it does |
|---|---|
| `saidonce` | counts the last 30 days (`--days N`) |
| `saidonce --no-examples` | the same without your own words, safe to share |
| `saidonce show FILE.jsonl` | prints the note for the last compaction of one chat |
| `saidonce --json` | the counts for a script |
| `saidonce --demo` | made-up data, to see the layout |

## How it works

1. It reads your messages from the chat file, also those you typed while Claude was working, and the answers you picked when Claude asked.
2. A message counts as lost when under half of its 4-word runs are in the summary. Explicit short boundaries such as `No push`, `Don't publish`, or `chỉ đọc` are kept if their complete word sequence is absent, not mistaken for short approval messages.
3. Lost messages with a word like *never*, *always* or *only* come first, then the newest. From a message over 300 characters it takes only the sentences with such a word, and from a very long sentence the part around that word. The whole note stays at about 6,000 characters.
4. The note tells Claude that these are wishes about how to work, not new orders. An old yes stays old.

No model call, no network, no data folder. One Python file.

## What we checked

All on 2026-12-27, before the short-boundary regression fix. The historical data and reported research results have not been rerun for that fix.

- **In real use:** one short chat in Claude Code with Haiku. We told `/compact` to leave out every rule. The summary had lost the rule and the hook gave it back.
- **Does Claude follow the words?** We tested the first version of this hook with Opus 5.6 on 8 invented wishes, 3 runs each. Followed 24 of 24 times with the note and 3 of 24 with the summary alone. Six old orders that were already done were never done again, 0 of 18. These chats were short and made up, so this shows that the note works, not how often you need it.
- **How much comes back?** We took real chats of 97 people from [SWE-chat](https://arxiv.org/abs/2604.20779), none of them used while we tuned the tool, and looked at the rule sentences that the last summary had lost. A rule counts as back when the words around it are back.

| Added after the summary | Lost rule sentences back, mean per person | 95 % interval | Median length |
|---|---|---|---|
| nothing | 0 % | | 0 |
| the newest messages, same space | 42 % | 35 to 49 % | 924 characters |
| asisaid 0.3.1 | 54 % | 48 to 61 % | 1,446 characters |
| **saidonce** | **97 %** | 94 to 99 % | 988 characters |

The measure is ours and uses the same idea of a rule sentence as the tool, which helps saidonce. asisaid also reminds Claude on every turn, which this does not count. A few very long chats lose more than fits: over all 2,994 sentences together it is 51 % for saidonce and 28 % for asisaid. We ran this half twice: version 0.1.0 cut long sentences before the rule, and our first measure could not see it. Both are repaired, and the first result is kept. Method and code: [study](study).

- **Do people repeat themselves because of the loss?** We expected yes and fixed the test before looking. The answer from 168 people: not shown. Wishes that get lost are repeated more often, but they were repeated more often before the compaction too. So we do not claim that saidonce saves you typing.
- **Does a rule survive a second compaction?** A first look says: less often. We took 50 lasting rules of 33 people in the same data. Claude Sonnet, without knowing which summary it read, found the rule in full or in part in 94 % of the first summaries and in 58 % of the second ones. That is fewer people than the 40 we had asked for beforehand, and no human checked the labels, so treat it as a hint. saidonce reads the whole chat file, so it also brings back rules from before an earlier compaction.
- **What is proven?** In [Lean](proofs/Note.lean): the pieces given back never pass the budget, each one was lost and is yours, the note is empty when nothing was lost, everything comes back when it fits, and small talk never takes the place of a rule. This is a proof about a model of the choice, so [compare.py](proofs/compare.py) checks the Python code against it on 4,000 random chats. How the chat file is read and which words mark a rule are tested, not proven.

## Limits

- A rule that Claude can see can still be broken. For "never delete" or "never push", use a permission rule or a hook that blocks the command.
- Rules that hold for every chat belong in `CLAUDE.md`.
- The word list covers English and Vietnamese, with a few words of Spanish, Portuguese, French, German and Chinese. Messages without a listed word still come back when there is room.
- In very long chats not everything fits into 6,000 characters.
- Claude Code only. The hook was run on macOS; the tests also run on Linux and Windows.

## Others who worked on this

- [asisaid](https://github.com/batuhangoktepe/asisaid) does more: it also reminds Claude on every turn, checks reply length, and works with Codex. saidonce does one thing: it compares with the summary and returns only what is missing.
- [Recall](https://github.com/FlineDev/Recall) keeps the whole conversation, with one more model call.
- The effect is known from research: [Governance Decay](https://arxiv.org/abs/2606.22528) and [The Compaction Cliff](https://arxiv.org/abs/2608.22752) measure how rules disappear, [I Told You Not To](https://arxiv.org/abs/2612.09551) shows that visible rules get broken too.

## More small tools for coding agents

- [babysat](https://github.com/technoob05/babysat) counts how often you type "continue", and why.
- [borrowram](https://github.com/technoob05/borrowram) finishes a job on another machine when your laptop runs out of memory.
- [boink](https://github.com/technoob05/boink) lets your own picture jump onto the screen when tests pass or fail.

Not connected to Anthropic. MIT license.
