---
name: bigdft-suite-integration-maintainer
description: Use this skill when synchronizing BigDFT-suite subtrees with their upstream library repositories, maintaining the suite-to-library CI cascade, reconciling subrepo divergence, or changing suite-wide build infrastructure such as the canonical configure (m4) macros propagated by Installer.py autogen. Do not use it for library-internal scientific implementation without repository synchronization or build-infrastructure work.
license: GPL-3.0-or-later
---
<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

# BigDFT Suite Integration Maintainer

The suite checkout is the authoritative integration view for component-library
source and CI changes. Its `check_library` jobs validate a bundled library and
publish it with `git subrepo push`; that push starts the library’s upstream CI.

## Suite-first publication rule

For every change to a bundled library, including a one-test CI correction:

1. Make the change in the corresponding subtree of
   `luigigenovese/bigdft-suite:devel`.
2. Commit and push the suite branch. Do not first fix only the standalone
   upstream library repository.
3. Let the suite pipeline’s matching `check_library` job validate the library
   and publish the subtree to its configured upstream branch.
4. Once the fork pipeline is suitable, create the
   `luigigenovese/devel` to `l_sim/devel` merge request. The target pipeline
   verifies the same cascade under the shared project configuration.

The rule keeps the suite snapshot, subrepo metadata, and library branches
aligned. It also avoids a later suite CI failure caused by a non-fast-forward
library update.

## Upstream divergence

Direct upstream changes are exceptional: use them only to reconcile an
already-diverged branch, respond to an upstream-only administrative need, or
merge an accepted upstream contribution. Immediately bring that result back
into the suite before further library work:

```sh
# git-subrepo must be available on PATH; use the .gitrepo remote and branch.
git subrepo pull futile
git push genovese devel
```

Read `<library>/.gitrepo` rather than guessing the remote or branch. If the
main worktree has unrelated tracked edits, perform the subrepo pull in an
isolated worktree and cherry-pick its resulting pull commit; never stash,
discard, or overwrite the unrelated work merely to satisfy git-subrepo.

Resolve generated-file conflicts by retaining the version appropriate to the
current build tooling, then complete the subrepo merge and commit normally.
After a direct upstream merge, verify that any CI fast-forward guard is
satisfied with `git merge-base --is-ancestor` before relying on its pipeline.

## CI configuration ownership

Nested library CI files in the suite are source copies that the suite cascade
publishes upstream. Keep shared CI policy and component-specific checks
aligned in both views through the suite-first flow. A common CI base must not
contain a rendered-page assertion that names one particular library; keep
library-specific documentation contracts in that library’s local CI file.

## Configure macros (m4)

The suite-level `m4/` directory is the canonical home of every proprietary
autoconf macro (`AX_*`). Component copies under `<module>/config/m4/` are
tracked so that standalone builds work, but they are refreshed from `m4/`:
`Installer.py autogen <module>` scans the module's `configure.ac`, finds the
files defining the macros it calls (and their dependencies) in `m4/`, and
copies them into the module's `AC_CONFIG_MACRO_DIR`.

To add or change a macro:

1. Edit or create `m4/<name>.m4`. Never patch only a component copy: the next
   autogen silently overwrites it.
2. Document it in `m4/docs/m4/<MACRO>.md` (same layout as the existing pages:
   purpose, behavior, output, notes) and list it in `m4/README.md`.
3. Call it from the module's `configure.ac`, and commit the refreshed
   component copy, which must stay identical to the canonical file
   (`cmp m4/<name>.m4 <module>/config/m4/<name>.m4`).
4. Validate through `python3 ./Installer.py -y autogen <module>` followed by a
   configure or build, not by configuring a component standalone inside the
   suite tree. In a container, run as a non-root user (`--user`): jhbuild
   refuses to run as root, the module list is then empty, and autogen does
   nothing without failing.

Prefer macros that only check and report (`AC_MSG_NOTICE`, `AC_MSG_ERROR`)
when the source itself can compute the value. Use `AC_SUBST` into a
`*.in` file, as `AX_MPI_COUNT_KIND` does with `fmpi-kind.inc.in`, only when the
value cannot be derived in the language itself. Do not make fypp-generated
sources depend on configure results.

## Boundaries

- Use component maintainer skills for scientific implementation details.
- Use this skill for repository topology, subrepo metadata, CI propagation,
  merge-request sequencing, and suite-wide configure macros.
- Do not force-push, rewrite branch history, or delete branches as a normal
  synchronization mechanism. The suite CI owns its configured subrepo push.
