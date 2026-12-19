---
name: wise-threads-maintainer
description: Use this skill when the user wants to develop, debug, review, test, package, document, or release wise-threads, including its immutable repository format, Codex adapters, CLI, MCP server, plugin, skills, synchronization, leases, archival, or WISE integration. Do not use it merely to publish or restore a thread with an installed wise-threads tool.
license: GPL-3.0-or-later
---

<!--
SPDX-License-Identifier: GPL-3.0-or-later
-->

# Skill: wise-threads Maintainer

## Purpose

Maintain `wise-threads`, the standalone filesystem repository, CLI, MCP server,
plugin and documentation for portable coding-agent conversations. The upstream
project is `https://gitlab.com/l_sim/sandboxing/wise-threads`; a normal local
checkout is `/workspace/Sync/gitprojects/wise-threads`.

The upstream repository's `skills/wise-threads/SKILL.md` is the canonical
runtime/user skill. This maintainer skill is the canonical routing and
maintenance knowledge in the central project-skills set. Update each in its
own repository when behavior changes; do not duplicate the runtime workflow
here.

## Scope and boundaries

Use this skill for:

- repository schemas, immutable objects, revision ancestry and merge behavior;
- native harness adapters, initially Codex rollout JSONL;
- CLI and MCP tools, plugin metadata and the upstream runtime skill;
- checkout state, advisory leases, divergence and takeover behavior;
- synchronization, bulk checkpointing, native archive/restore and deletion safety;
- tests, packaging, GitLab CI, Pages, `llms.txt` and release work;
- integration points that WISE consumes.

Use `wise-container-maintainer` for WISE Compose mounts, images, lifecycle
commands and launcher-host integration. When a change spans both projects,
stabilize and test the `wise-threads` contract first, then update WISE to
consume that released behavior.

Ordinary thread publication or restoration belongs to the installed upstream
`wise-threads` skill and MCP server, not this maintainer role.

## Non-negotiable invariants

- Logical thread identity is repository-generated and independent of machine,
  WISE session, home path, harness and native thread ID.
- Canonical synchronized data is immutable and content-addressed. A live shared
  SQLite database must not become repository state.
- Machine and checkout labels are provenance, never categorization or identity.
- Import verifies content and refuses to overwrite a differing native file.
- Never export authentication, configuration, memory, logs, queues or unrelated
  harness databases as part of a thread revision.
- Never edit Zed's internal database to simulate import.
- Eventual file synchronization cannot guarantee strict offline locking.
  Preserve competing revisions as forks; require an atomic coordinator for
  strict mutual exclusion.
- Export/checkpoint, native archive and deletion are separate operations.
  Automatic checkpointing must never delete native state.
- Do not claim exact native resume for a harness/version combination without a
  disposable round-trip test.

## Development workflow

Before editing, inspect `README.md`, `docs/design.md`,
`docs/repository-format.md`, the affected adapter and tests. Preserve unrelated
worktree changes.

Keep these surfaces aligned when their behavior changes:

```text
src/wise_threads/       core, adapters, CLI and MCP server
tests/                  disposable-home and corruption tests
skills/wise-threads/    runtime/user behavior and safety boundaries
plugin.json, .mcp.json  plugin and MCP packaging
docs/, mkdocs.yml       human and LLM documentation
.gitlab-ci.yml          test and Pages publication
```

Repository-format changes should be additive where possible. Retain old
readers or provide an explicit, tested migration; never rewrite published
objects in place. Tests should exercise interruption, corruption, duplicate
publication, non-overwriting import, divergent revisions and out-of-order
synchronization as those capabilities are added.

## Validation

Use the project-local environment when present, otherwise create one:

```bash
cd /workspace/Sync/gitprojects/wise-threads
uv venv
uv pip install --python .venv/bin/python -e '.[test,docs]'
.venv/bin/pytest -q
python3 ~/.codex/skills/.system/skill-creator/scripts/quick_validate.py skills/wise-threads
.venv/bin/mkdocs build --strict -d public
.venv/bin/python scripts/build_llms.py public
uv build
```

Use only disposable homes for integration tests. A basic Codex test creates a
thread in home A, publishes one rollout, imports it into empty home B, resumes
by native ID, continues it, publishes a child revision, and restores that
revision into A. Keep recovery canaries out of the retrieval prompt and verify
their hashes independently.

Cross-version, Zed/ACP, active-writer, lease and deletion tests are separate
claims and must have separate evidence. Never rehearse deletion in a real home.

## Documentation and release

When CLI or MCP behavior changes, update the runtime skill and relevant docs in
the same commit. A strict Pages build must regenerate non-empty `llms.txt` and
`llms-full.txt`. Update plugin/package versions together for releases.

Push or create merge requests only when authorized. After publication, inspect
both the test and Pages jobs; a successful local build does not prove that the
published plugin or site uses the intended revision.
