# Notices and Attributions

This repository contains GPL-3.0-or-later skill files and examples for AI-assisted project usage, maintenance, and workflow support.

Some files may contain short snippets adapted from upstream open-source projects. Where applicable, attribution should be provided here.

## General Policy

When a skill includes an adapted snippet, record:

- upstream project name;
- upstream license;
- source file or documentation page, when known;
- repository file containing the snippet.

## BigDFT

Some examples may be adapted from BigDFT usage patterns or documentation.

Upstream project: BigDFT  
Upstream license: see the BigDFT upstream repository  
Relevant files:

```text
skills/bigdft-atlab-maintainer/SKILL.md
skills/bigdft-input-preparation/SKILL.md
skills/bigdft-input-variable-maintainer/SKILL.md
skills/bigdft-installation/SKILL.md
skills/bigdft-liborbs-maintainer/SKILL.md
skills/bigdft-linear-scaling/SKILL.md
skills/bigdft-logfile-analysis/SKILL.md
skills/bigdft-projectors-maintainer/SKILL.md
skills/bigdft-pseudopotentials/SKILL.md
skills/bigdft-systems-api-user/SKILL.md
skills/bigdft-workflows/SKILL.md
examples/bigdft/
```

## william-dawson/bigdft-skills

Several role-specific skill files were adapted from the public Claude Code
plugin repository `william-dawson/bigdft-skills`.

Source repository: `git@github.com:william-dawson/bigdft-skills.git`  
Source commit: `3ee7e78b2443da258e37c8e7b18b79c4b1af9b4a`  
Upstream plugin metadata license: MIT  
Upstream author metadata: William Dawson

The source skills were converted from topic-only Claude plugin skill names into
the portable `skills/<project>-<role>/SKILL.md` layout, given GPL-3.0-or-later
frontmatter for this repository, and annotated with source provenance comments.

Relevant source-to-repository mappings:

```text
skills/atlab/SKILL.md              -> skills/bigdft-atlab-maintainer/SKILL.md
skills/dataset/SKILL.md            -> skills/remotemanager-hpc-workflows/SKILL.md
skills/futile/SKILL.md             -> skills/futile-maintainer/SKILL.md
skills/input/SKILL.md              -> skills/bigdft-input-preparation/SKILL.md
skills/install/SKILL.md            -> skills/bigdft-installation/SKILL.md
skills/liborbs/SKILL.md            -> skills/bigdft-liborbs-maintainer/SKILL.md
skills/linear-scaling/SKILL.md     -> skills/bigdft-linear-scaling/SKILL.md
skills/logfile/SKILL.md            -> skills/bigdft-logfile-analysis/SKILL.md
skills/projectors/SKILL.md         -> skills/bigdft-projectors-maintainer/SKILL.md
skills/pseudopotentials/SKILL.md   -> skills/bigdft-pseudopotentials/SKILL.md
skills/psolver/SKILL.md            -> skills/psolver-maintainer/SKILL.md
skills/remote/SKILL.md             -> skills/remotemanager-hpc-workflows/SKILL.md
skills/systems/SKILL.md            -> skills/bigdft-systems-api-user/SKILL.md
skills/variables/SKILL.md          -> skills/bigdft-input-variable-maintainer/SKILL.md
```

## BigDFT-group/BigDFT-Agents

Further content was merged from the `bigdft` and `bigdft-dev` plugins of
`BigDFT-group/BigDFT-Agents`, the continuation of `william-dawson/bigdft-skills`.

Source repository: `git@github.com:BigDFT-group/BigDFT-Agents.git`  
Source commit: `aeee37c2006cd5894f28ad9ca6c6c3865561e022`  
Upstream license: not declared at that commit (no LICENSE file, no manifest
license field). The upstream author confirmed on 2026-12-03 the same terms as
`william-dawson/bigdft-skills`: MIT, included here under GPL-3.0-or-later with
attribution.  
Upstream author metadata: William Dawson

Relevant source-to-repository mappings:

```text
plugins/bigdft/skills/bigdft-input/SKILL.md                -> skills/bigdft-input-preparation/SKILL.md
plugins/bigdft/skills/bigdft-install/SKILL.md              -> skills/bigdft-installation/SKILL.md
plugins/bigdft/skills/bigdft-linear-scaling/SKILL.md       -> skills/bigdft-linear-scaling/SKILL.md
plugins/bigdft-dev/skills/bigdft-dev-linear-scaling/SKILL.md -> skills/bigdft-linear-scaling-maintainer/SKILL.md
plugins/bigdft-dev/skills/bigdft-dev-futile/SKILL.md       -> skills/futile-maintainer/SKILL.md
```

## PSolver

Some examples may be adapted from PSolver usage patterns or documentation.

Upstream project: PSolver  
Upstream license: see the PSolver upstream repository  
Relevant files:

```text
skills/psolver-api-user/SKILL.md
skills/psolver-maintainer/SKILL.md
skills/psolver-ci-debugging/SKILL.md
```

## Futile

Some examples may be adapted from Futile usage patterns or documentation.

Upstream project: Futile  
Upstream license: see the Futile upstream repository  
Relevant files:

```text
skills/futile-api-user/SKILL.md
skills/futile-maintainer/SKILL.md
```

## RemoteManager

Some examples may be adapted from RemoteManager usage patterns or documentation.

Upstream project: RemoteManager  
Upstream license: see the RemoteManager upstream repository  
Relevant files:

```text
skills/remotemanager-hpc-workflows/SKILL.md
```

## WISE

Some examples may be adapted from WISE usage patterns or documentation.

Upstream project: WISE  
Upstream license: see the WISE upstream repository  
Relevant files:

```text
skills/wise-container-maintainer/SKILL.md
examples/wise/
```

## wise-threads

The maintenance workflow describes the standalone wise-threads project.

- Upstream project: wise-threads
- Upstream URL: https://gitlab.com/l_sim/sandboxing/wise-threads
- Upstream license: Apache-2.0
Relevant file:

```text
skills/wise-threads-maintainer/SKILL.md
```
