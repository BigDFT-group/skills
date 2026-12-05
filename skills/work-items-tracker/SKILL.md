---
name: work-items-tracker
description: Use this skill when the user wants to record, review, update, or close work items (to-dos, follow-ups, open decisions) in their private work-items project (GitLab issues of a private project), when a long conversation has produced action items that must survive the conversation, or when the user asks what is pending. Do not use it for project issue trackers meant for other people (post those as GitLab or GitHub issues instead), nor for scientific handover material (use a research capsule).
license: GPL-3.0-or-later
---

<!--
SPDX-License-Identifier: GPL-3.0-or-later
-->

# Skill: Work Items Tracker

## Purpose

Keep a durable, self-contained list of work items as the issues of a private GitLab
project, so that action items born in one conversation (or one agent, or one computer)
are not lost and can be picked up in any other conversation that knows nothing about their origin.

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

The project is private to one user and configured locally, never hard-coded in the skill.
Read, in this order:

1. the environment variable `WORK_ITEMS_REPO` (local checkout path);
2. the file `~/.config/work-items/config` with lines `repo = <local path>`,
   `remote = <git URL>` and, optionally, `project = <group/name>` (the GitLab path;
   if absent, derive it from `remote`).

If neither exists, ask the user where the project is; do not create one silently.
Creating the remote project (for example a private GitLab project) is an outward-facing
action: it needs the user's explicit go. Use the `glab` login already on disk; never
start a login flow.

## Project Layout

The **issues** of the project are the work items: the GitLab issue list and board are the
human-readable view, and the issue number is the item id. The Git repository only holds:

```text
README.md                 conventions and the push authorization
INDEX.md                  snapshot of the issues, generated, never edited by hand
tools/issues_index.py     regenerates INDEX.md; --ready lists where to start
items/                    file-based items from before a migration, read-only history
```

Labels:

- `area-<topic>`: one or more per issue (create a new area label when needed);
- `priority-high` or `priority-low` (normal priority has no label);
- `status-in-progress`, `status-blocked` (say what it waits for), `decision-needed`
  (state the question); an open issue without status label is simply open;
- closed issue = done; closed with `dropped` = abandoned, with the reason in a comment.

Relations (GitLab Free has no blocking links):

- "related" links between issues for topics that share context;
- dependencies as a line `Depends on: #12, #15` in the description. An open issue is
  **ready** when all its dependencies are closed and it is not `status-blocked`;
  `tools/issues_index.py --ready` lists them, to decide where a new activity starts.
  On a tier with blocking links, use them as well.

## Issue Format

Every issue must be understandable by someone who never saw the conversation it came from.
Title: short and specific. Description:

```markdown
**Origin:** capsules conversation (Slack #capsules), 2026-12-04
**Decision needed:** go to push and open the MR
Depends on: #2

**Links:**
- branch fix/unitary-test-exact-values, commit cd18a49d1 (local, not pushed)

## Context
How the item arose, with the facts needed to understand it (what failed, where, measured
values), written in full sentences. No "as discussed above".

## Goal
What "done" means, verifiably.

## Next steps
- [ ] concrete, ordered actions (task list, ticked as they are done)
```

Progress goes in **comments** (dated facts: commits, measurements, decisions), not in
rewrites of the Context. Keep the description's Next steps and Decision line current.

## Agent Responsibilities

The agent should:

- at the start of a session that continues earlier work, list the open issues (or run
  `tools/issues_index.py --ready`); mention those relevant to the current task;
- search existing issues (open and closed: title, labels, text) before adding one, and
  comment on or update an existing issue instead of duplicating;
- add "related" links and `Depends on:` lines when an issue builds on another;
- during a long conversation, keep a draft list of new or changed items and, at natural
  checkpoints and at the end, propose the additions and updates to the user;
- write each item self-contained: context, measured facts, paths, branch and commit ids,
  links; prefer absolute dates;
- close issues only with evidence (merged MR, posted issue, published capsule, test output),
  given in a closing comment;
- re-read an issue (description, labels, latest comments) right before changing it: other
  conversations and computers update the same project, and a status or next step they set
  must not be overwritten from a stale view (if they disagree with yours, keep theirs and
  explain in a comment);
- prefer comments to description rewrites, so the history stays visible;
- after a batch of changes, regenerate `INDEX.md` with `tools/issues_index.py` and commit
  the snapshot; create, update and push according to the project's authorization (see
  "Push authorization" below).
- before a conversation ends, or when the user asks whether it can be closed, go through
  all the action items the conversation produced and report them in one list: each one is
  either **treated** (with its evidence: commit, merge request, release, test output) or
  **recorded** in the work-items project (issue number). Name explicitly anything that is
  neither, and propose an issue for it. The user
  then knows the conversation can be closed without losing anything.

The agent should not:

- record secrets, tokens or the content of credential files;
- copy third-party confidential material into items: link to it instead;
- close issues on its own judgment without evidence;
- delete issues or comments, or rewrite Git history (close as `dropped` with a reason instead);
- make the project or its issues public, or mention third parties who should not be notified.

## Push Authorization

The README of the work-items project states how agents may write to it (creating,
editing, commenting, labelling or closing issues, and pushing snapshots):

- **none** (default): write only after the user's go for that change;
- **conditional standing authorization**: the agent may create and update issues and push
  snapshots without asking, but must announce every autonomous change clearly in the
  conversation, at the time it happens, with the issue numbers (and the commit id of a
  pushed snapshot), so that the user can ask for them to be reverted. Do not file
  half-finished issues that the next turns will change:
  wait until they are stable. The user can revoke the authorization at any time; record the
  revocation in the README and fall back to "none".

A revert requested by the user is a new edit or comment (or `git revert` for a snapshot),
never a deletion or history rewrite.

## Common Tasks

- "What is pending?": list open issues grouped by label, `decision-needed` first; give the
  ready list.
- "Where should I start?": `tools/issues_index.py --ready`, ordered by priority.
- "Track this": draft the issue (title, labels, description), show it, create it after
  confirmation (or under the standing authorization, announcing it).
- "Sync the to-dos of this conversation": compare the conversation's action items with the
  open issues, propose new issues and comments, apply after confirmation.
- "Close X": closing comment with the evidence, then close (add `dropped` if abandoned).
- "Can this conversation be closed?": list the conversation's action items as treated
  (evidence) or recorded (issue number); file the missing ones first.

## Essential Commands and Workflows

```bash
cfg=~/.config/work-items/config
repo="${WORK_ITEMS_REPO:-$(sed -n 's/^repo *= *//p' "$cfg")}"
proj="$(sed -n 's/^project *= *//p' "$cfg")"     # e.g. user/work-items
glab issue list -R "$proj" --per-page 100                 # open issues
glab issue list -R "$proj" --label decision-needed
glab issue view 12 -R "$proj" --comments
glab issue create -R "$proj" -t "Title" -l "area-bigdft,priority-high" -d "$(cat /tmp/desc.md)"
glab issue note 12 -R "$proj" -m "2026-12-05: commit abc123 pushed, test X passes"
glab issue update 12 -R "$proj" --label status-in-progress    # --unlabel to remove
glab issue close 12 -R "$proj"                                 # after the evidence comment
# related link (no glab subcommand):
glab api --method POST "projects/${proj//\//%2F}/issues/12/links" \
  -f target_project_id="$proj" -f target_issue_iid=15 -f link_type=relates_to
# snapshot
python3 "$repo/tools/issues_index.py" --project "$proj"
git -C "$repo" add INDEX.md && git -C "$repo" commit -m "INDEX: snapshot" && git -C "$repo" push
```

Long descriptions: write them to a file and pass the content, rather than quoting in the
shell. Never pass tokens on the command line; `glab` uses its stored login.

## Essential Snippets

`tools/issues_index.py`, the snapshot and ready-list tool (copy it into a new project):

```python
#!/usr/bin/env python3
"""Regenerate INDEX.md from the GitLab issues of the work-items project.

The issues are the source of truth; INDEX.md is a readable snapshot kept in Git
so that the list survives offline and its history shows how the work evolved.

Dependencies are written in the issue description as lines such as
``Depends on: #12, #15`` (GitLab Free has no "blocked by" links). An open issue
is *ready* when every issue it depends on is closed and it is not labelled
``status-blocked``.

Usage: python3 tools/issues_index.py [--project luigigenovese/work-items] [--ready]
Needs an authenticated ``glab`` (no token is read or printed by this script).
"""
import argparse
import json
import pathlib
import re
import subprocess
import urllib.parse

DEP_RE = re.compile(r"^\s*(?:\*\*)?depends on:?(?:\*\*)?:?\s*(.+)$", re.I | re.M)


def glab_get(path):
    out = subprocess.run(["glab", "api", "--paginate", path], check=True,
                         capture_output=True, text=True).stdout
    # --paginate concatenates JSON arrays: "[...][...]"
    return json.loads("[" + out.strip().replace("][", ",")[1:-1] + "]") if out.strip() else []


def deps_of(description):
    deps = set()
    for m in DEP_RE.finditer(description or ""):
        deps.update(int(n) for n in re.findall(r"#(\d+)", m.group(1)))
    return sorted(deps)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", default="luigigenovese/work-items")
    ap.add_argument("--ready", action="store_true", help="print the ready issues only")
    a = ap.parse_args()
    proj = urllib.parse.quote(a.project, safe="")
    issues = glab_get(f"projects/{proj}/issues?per_page=100&state=all")
    state = {i["iid"]: i["state"] for i in issues}
    rows = []
    for i in sorted(issues, key=lambda i: i["iid"]):
        labels = set(i["labels"])
        deps = deps_of(i["description"])
        pending = [d for d in deps if state.get(d) != "closed"]
        if i["state"] == "closed":
            group = "dropped" if "dropped" in labels else "done"
        elif "decision-needed" in labels:
            group = "waiting-decision"
        elif "status-blocked" in labels or pending:
            group = "blocked"
        elif "status-in-progress" in labels:
            group = "in-progress"
        else:
            group = "open"
        ready = i["state"] == "opened" and not pending and "status-blocked" not in labels
        prio = "high" if "priority-high" in labels else "low" if "priority-low" in labels else "normal"
        area = ", ".join(sorted(l[5:] for l in labels if l.startswith("area-")))
        rows.append(dict(iid=i["iid"], title=i["title"], url=i["web_url"], group=group,
                         ready=ready, prio=prio, area=area,
                         deps=" ".join(f"#{d}" for d in deps)))
    if a.ready:
        for r in rows:
            if r["ready"]:
                print(f"#{r['iid']:<4} {r['prio']:<6} {r['group']:<16} {r['title']}")
        return
    order = ["waiting-decision", "blocked", "in-progress", "open", "done", "dropped"]
    lines = ["# Work items (snapshot of the GitLab issues, generated by tools/issues_index.py)", "",
             "Do not edit by hand: the issues are the source of truth.", "",
             "Ready to start (open, dependencies closed, not blocked): "
             + (", ".join(f"[#{r['iid']}]({r['url']})" for r in rows
                          if r["ready"] and r["group"] in ("open", "in-progress")) or "none"), ""]
    for g in order:
        grp = [r for r in rows if r["group"] == g]
        if not grp:
            continue
        lines += [f"## {g} ({len(grp)})", "",
                  "| issue | priority | area | title | depends on |", "|---|---|---|---|---|"]
        lines += [f"| [#{r['iid']}]({r['url']}) | {r['prio']} | {r['area']} | {r['title']} | {r['deps']} |"
                  for r in grp]
        lines.append("")
    root = pathlib.Path(__file__).resolve().parent.parent
    (root / "INDEX.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"INDEX.md: {len(rows)} issues")


if __name__ == "__main__":
    main()
```

## Safety and Boundaries

- The project must stay private; check its visibility before the first write.
- Writes to shared services (issue trackers, chat channels) remain separate actions with
  their own go; the work-items project only links to them.
- Do not include confidential material from third parties.
- Ask for clarification when an item's scope or owner is unclear.

## Licensing Notes

This skill file is licensed under GPL-3.0-or-later unless otherwise stated. The content
of a user's work-items project belongs to that user and is not covered by this license.

## References

- Research capsules for scientific handover: https://github.com/BigDFT-group/capsule-maker
