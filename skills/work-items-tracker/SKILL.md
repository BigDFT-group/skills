---
name: work-items-tracker
description: Use this skill when the user wants to record, review, update, or close work items (to-dos, follow-ups, open decisions) in their private work-items Git repository, when a long conversation has produced action items that must survive the conversation, or when the user asks what is pending. Do not use it for project issue trackers meant for other people (post those as GitLab or GitHub issues instead), nor for scientific handover material (use a research capsule).
license: GPL-3.0-or-later
---

<!--
SPDX-License-Identifier: GPL-3.0-or-later
-->

# Skill: Work Items Tracker

## Purpose

Keep a durable, self-contained list of work items in a private Git repository, so that
action items born in one conversation (or one agent, or one computer) are not lost and
can be picked up in any other conversation that knows nothing about their origin.

## Scope

This skill is for:

- adding an item when a conversation produces an action, a pending decision or a follow-up;
- reviewing the open items at the start of a session, on request, or periodically during
  a long conversation;
- updating an item (progress, new evidence, links to commits, merge requests, issues,
  capsules) and closing it with the evidence of completion;
- producing a summary of what is pending, grouped by area and by needed decision.

This skill is not for:

- issues that other people must see: post them on the project tracker and link them from the item;
- research results and their evidence: those belong in a research capsule;
- secrets, tokens, credentials or personal data of third parties: never write them in an item.

## Configuration (per user)

The repository is private to one user and configured locally, never hard-coded in the skill.
Read, in this order:

1. the environment variable `WORK_ITEMS_REPO` (local checkout path);
2. the file `~/.config/work-items/config` with lines `repo = <local path>` and
   `remote = <git URL>`.

If neither exists, ask the user where the repository is; do not create one silently.
Creating the remote project (for example a private GitLab project) is an outward-facing
action: it needs the user's explicit go.

## Repository Layout

```text
README.md                 conventions (this layout, statuses, how to add an item)
items/<id>-<slug>.md      one file per item
INDEX.md                  generated overview, never edited by hand
tools/index.py            regenerates INDEX.md from the item headers
```

`<id>` is `YYYYMMDD-NN` (creation date and a sequence number of that day), so ids are
unique without a central counter and sort chronologically.

## Item Format

Every item must be understandable by someone who never saw the conversation it came from.

```markdown
---
id: 20261204-03
title: Exact test values for the sumrho transposition check
status: in-progress        # open | in-progress | blocked | waiting-decision | done | dropped
priority: high             # high | normal | low
area: [bigdft, tests]
created: 2026-12-04
updated: 2026-12-04
origin: "capsules conversation (Slack #capsules), 2026-12-04"
links:
  - "branch fix/unitary-test-exact-values, commit cd18a49d1 (local, not pushed)"
decision_needed: "go to push and open the MR"
---

## Context
How the item arose, with the facts needed to understand it (what failed, where, measured
values), written in full sentences. No "as discussed above".

## Goal
What "done" means, verifiably.

## Next steps
- concrete, ordered actions

## Log
- 2026-12-04: created; local commit cd18a49d1, linear base checks give 0.0 under ifx fast math.
```

## Agent Responsibilities

The agent should:

- at the start of a session that continues earlier work, pull the repository and read
  `INDEX.md`; mention the open items relevant to the current task;
- search existing items (title, area, links) before adding one, and update instead of duplicating;
- during a long conversation, keep a draft list of new or changed items and, at natural
  checkpoints and at the end, propose the additions and updates to the user;
- write each item self-contained: context, measured facts, paths, branch and commit ids,
  links; prefer absolute dates;
- close items only with evidence (merged MR, posted issue, published capsule, test output),
  and record it in the log;
- pull right before editing and re-read every item you change: other conversations and
  computers update the same repository, and a status or next step they set must not be
  overwritten from a stale view (if they disagree with yours, keep theirs and log why);
- regenerate `INDEX.md` with `tools/index.py` before committing;
- commit with a message naming the items touched, and push according to the repository's
  authorization (see "Push authorization" below).
- before a conversation ends, or when the user asks whether it can be closed, go through
  all the action items the conversation produced and report them in one list: each one is
  either **treated** (with its evidence: commit, merge request, release, test output) or
  **recorded** in the work-items repository (item id, and the commit id of the push that
  stored it). Name explicitly anything that is neither, and propose an item for it. The user
  then knows the conversation can be closed without losing anything.

The agent should not:

- record secrets, tokens or the content of credential files;
- copy third-party confidential material into items: link to it instead;
- mark items done on its own judgment without evidence;
- rewrite or delete the history of items (close as `dropped` with a reason instead).

## Push Authorization

The README of the work-items repository states how agents may push:

- **none** (default): push only after the user's go for that push;
- **conditional standing authorization**: the agent may push new or updated items without
  asking, but must announce every autonomous push clearly in the conversation, at the time
  it happens, with the commit id and the items added or changed, so that the user can ask
  for them to be reverted. Do not push half-finished items that the next turns will change:
  wait until they are stable. The user can revoke the authorization at any time; record the
  revocation in the README and fall back to "none".

A revert requested by the user is a new commit (`git revert`), never a history rewrite.

## Common Tasks

- "What is pending?": read `INDEX.md`, list open, in-progress, blocked and
  waiting-decision items, decisions first.
- "Track this": create an item from the current context, show it, commit after confirmation.
- "Sync the to-dos of this conversation": compare the conversation's action items with the
  repository, propose new items and updates as a diff, apply after confirmation.
- "Close X": update status, add the evidence to the log, regenerate the index.
- "Can this conversation be closed?": list the conversation's action items as treated
  (evidence) or recorded (item id, push commit); file the missing ones first.

## Essential Commands and Workflows

```bash
repo="${WORK_ITEMS_REPO:-$(sed -n 's/^repo *= *//p' ~/.config/work-items/config)}"
git -C "$repo" pull --ff-only
python3 "$repo/tools/index.py"            # regenerate INDEX.md
git -C "$repo" add items INDEX.md
git -C "$repo" commit -m "items: add 20261204-03; close 20261201-02"
git -C "$repo" push                       # only with the user's go
```

## Essential Snippets

A minimal `tools/index.py`, grouping items by status from their YAML header:

```python
import pathlib, re, sys
import yaml

root = pathlib.Path(__file__).resolve().parent.parent
order = ["waiting-decision", "blocked", "in-progress", "open", "done", "dropped"]
items = []
for p in sorted((root / "items").glob("*.md")):
    text = p.read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not m:
        sys.exit(f"{p.name}: missing YAML header")
    head = yaml.safe_load(m.group(1))
    items.append((head, p.name))
lines = ["# Work items (generated by tools/index.py, do not edit)", ""]
for status in order:
    group = [(h, n) for h, n in items if h.get("status") == status]
    if not group:
        continue
    lines += [f"## {status} ({len(group)})", "", "| id | priority | area | title | decision needed |", "|---|---|---|---|---|"]
    for h, n in group:
        area = ", ".join(h.get("area", []))
        lines.append(f"| [{h['id']}](items/{n}) | {h.get('priority', '')} | {area} | {h['title']} | {h.get('decision_needed', '')} |")
    lines.append("")
(root / "INDEX.md").write_text("\n".join(lines), encoding="utf-8")
```

## Safety and Boundaries

- The repository must stay private; check the project visibility before the first push.
- Writes to shared services (issue trackers, chat channels) remain separate actions with
  their own go; the work-items repository only links to them.
- Do not include confidential material from third parties.
- Ask for clarification when an item's scope or owner is unclear.

## Licensing Notes

This skill file is licensed under GPL-3.0-or-later unless otherwise stated. The content
of a user's work-items repository belongs to that user and is not covered by this license.

## References

- Research capsules for scientific handover: https://github.com/BigDFT-group/capsule-maker
