# agystack

[![CI](https://github.com/jtaroreh/agystack/actions/workflows/ci.yml/badge.svg)](https://github.com/jtaroreh/agystack/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Antigravity Plugin](https://img.shields.io/badge/Antigravity-Plugin-purple.svg)](https://antigravity.google)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](./pyproject.toml)
[![Bun 1.0+](https://img.shields.io/badge/Bun-1.0%2B-orange.svg)](https://bun.sh)

**agystack** is an agentic engineering framework for Google Antigravity, created by [Joel Taroreh](https://x.com/joeltaroreh). It equips autonomous agents with a set of rigorous skills, playbooks, and cloud swarms built on the anti-slop foundation of [poteto](https://x.com/poteto)'s Cursor pstack.

Where pstack brought anti-slop rigor to editor chats, **agystack expands it into a distributed, multi-tier engineering fleet**:

- **Google Cloud Run Fleets (`/cloud-swarm`).** When local machines hit limits, fan out across headless cloud containers. Fleet workers run in parallel, stream real-time milestones, and deliver isolated candidate patches to GCS without git worktree collisions.
- **The `/loop` Hillclimb Engine.** Run automated hypothesis-and-verify loops against a concrete test command (`--verify "<cmd>"`). agystack applies discrete edits, reverts regressions, and reactively iterates until green without manual babysitting.
- **Automated PR Babysitting & Stack Shipping (`watch-pr`).** Eliminate GitHub PR friction. Dedicated tooling monitors CI checks, detects merge conflicts across Graphite stacks, and triages review comments. Real defects get fixed with runtime reproduction, while bot noise gets dismissed with concrete reasons.
- **Adversarial Reviews & Bakeoffs (`/interrogate`, `/arena`).** Prevent single-agent blind spots. Dispatch concurrent reviewers to attack diffs from independent angles before shipping, or run competing candidate implementations in parallel worktrees and graft winning pieces sequentially.
- **Subagent Context Isolation & Anti-Slop Discipline (`/deslop`, `comment-sicko`).** Coordinator contexts stay fast and clean by delegating code modifications over 50 lines to isolated subagents, while dedicated reviewers actively strip defensive bloat, AI apologies, and narrative comments before merge.

Underneath the platform additions is the core engineering philosophy that started it:

> "i'm not a president or ceo, but i've worked with millions of lines of code at Meta, Netflix, and Cursor. i'm also on the react core team where i help build and maintain react compiler.
> 
> there's a growing sense that ai writes too much slop code. i agree. i don't want to ship like a team of twenty slop artists. throughput without quality is not a goal i aspire to. if you want to go fast, go deep first."
> 
> — [Lauren Tan (poteto)](https://x.com/poteto)

**The goal is not to maximize lines of code.** In fact, it is the opposite. agystack helps you write less code, verify every change against real runtime evidence, and scale parallel work without multiplying slop.

Fork it. Improve it. Make it yours. PRs are welcome! 

## install (Antigravity)

this repository is **agystack**, the agentic engineering framework for Google Antigravity created by Joel Taroreh, built on Lauren Tan's pstack.

### prerequisites

- `bun` (v1.0+) is used for PR babysitting (`watch-pr`). Orchestration is native agentic markdown via Brain Artifacts. Node.js is not supported.
- `gh` (GitHub CLI) is required for PR automation and preflight checks.
- `gt` (Graphite CLI) is recommended for stacked PRs.

### installation methods

#### Option 1: Antigravity Marketplace (Recommended)

From the Antigravity CLI:
```bash
agy plugin install agystack
```

Or inside the Antigravity App:
1. Open the left sidebar and select **Customizations**.
2. Switch to the **Marketplace** tab.
3. Search for `agystack` and click **Install**.

#### Option 2: Ask the agent

In any conversation turn, prompt:
```text
install this antigravity plugin for me: https://github.com/jtaroreh/agystack
```

#### Option 3: Manual Git Clone

Global install (all workspaces):
```bash
git clone https://github.com/jtaroreh/agystack.git ~/.gemini/config/plugins/agystack
```

Workspace-local install:
```bash
git clone https://github.com/jtaroreh/agystack.git .agents/plugins/agystack
```

Native Antigravity tools (`invoke_subagent`, `run_workflow` / `/run-workflow`, `run_command`, `manage_task`, `schedule`, `ask_question`, **Orchestrator** model mode, native `/swarm`, `/boost`, `/teamwork`, and visual Artifacts) are documented in [`skills/poteto-mode/references/antigravity-tools.md`](./skills/poteto-mode/references/antigravity-tools.md).

Restart Antigravity or open a new chat after install.

## get started

two steps:

1. run [`/setup-agystack`](./skills/setup-agystack/SKILL.md) and choose which models you want, choose if you want to setup cloud swarm with Google Cloud auth. 
2. use [`/agystack`](./skills/agystack/SKILL.md) or [`/poteto-mode`](./skills/poteto-mode/SKILL.md) whenever you're doing anything that requires rigor.

new here? the [agystack guide](./docs/guide/README.md) walks you through a first real task, from setup and prompting through verification and overnight runs.

that's it. the other skills are situational; the mode skill uses them for you as needed. out of the box on Antigravity the mode splits work by model tier: exploration, investigators, and swarm workers run on `flash`, while implementation, judgment, and synthesis roles use `inherit` (your active chat model). the default review and runner panel is `inherit` / `flash` / `pro`. [`/setup-agystack`](./skills/setup-agystack/SKILL.md) changes any of it.

## usage

use [`/agystack`](./skills/agystack/SKILL.md) or [`/poteto-mode`](./skills/poteto-mode/SKILL.md) at the start of a task. it reads your request, picks from a set of playbooks, and runs the other skills as the steps need them.

### just use [`/agystack`](./skills/agystack/SKILL.md) or [`/poteto-mode`](./skills/poteto-mode/SKILL.md)

this skill is the main shortcut. i use it whenever i need the agent to do rigorous engineering work. it comes with 23 playbooks:

```
/poteto-mode this pr has a subtle bug where the scroll drifts every 750ms even when idle. repro
first, then fix and verify.
```

```
/poteto-mode i'm going to bed. land the stack even if ci flakes. i want everything merged by
morning.
```

<details>
<summary>the 23 playbooks</summary>

| playbook | for |
|---|---|
| [investigation](./skills/poteto-mode/playbooks/investigation.md) | a read-only question. how does x work, why was y built this way, are we sure. |
| [bug fix](./skills/poteto-mode/playbooks/bug-fix.md) | reproduce a defect, root-cause it, and fix with runtime evidence. |
| [perf](./skills/poteto-mode/playbooks/perf-issue.md) | trace a measured slowness and improve it against a baseline. |
| [hillclimb](./skills/poteto-mode/playbooks/hillclimb.md) | sustained, scientific improvement of one metric against a target, looping hypotheses with before/after measurement and one commit per accepted win. |
| [runtime forensics](./skills/poteto-mode/playbooks/runtime-forensics.md) | diagnose a live symptom (leak, idle-cpu spin, glitch) from instrumentation. |
| [trace forensics](./skills/poteto-mode/playbooks/trace-forensics.md) | diagnose a captured profiling artifact (cpuprofile, trace, spindump, heap snapshot). |
| [feature](./skills/poteto-mode/playbooks/feature.md) | new or changed behavior, built from a named data shape. |
| [refactoring](./skills/poteto-mode/playbooks/refactoring.md) | a behavior-preserving change to structure or shape. |
| [prototype](./skills/poteto-mode/playbooks/prototype.md) | a throwaway sketch to make a design or behavioral decision cheaply, or to settle an empirical fork by observing it. |
| [visual parity](./skills/poteto-mode/playbooks/visual-parity.md) | pixel-exact ui equivalence between two implementations. |
| [authoring a skill](./skills/poteto-mode/playbooks/authoring-a-skill.md) | writing or editing a SKILL.md. |
| [eval](./skills/poteto-mode/playbooks/eval.md) | test how a skill or prompt change affects agent behavior, blinded. |
| [babysit](./skills/poteto-mode/playbooks/babysit.md) | drive a pr or a stack to merge-ready: conflicts, review threads, ci. |
| [shipping](./skills/poteto-mode/playbooks/shipping.md) | independently verify a green stack, then land the contiguous verified run with graphite merge-when-ready. |
| [autonomous run](./skills/poteto-mode/playbooks/autonomous-run.md) | drive a long task to completion without stopping. |
| [orchestrate](./skills/poteto-mode/playbooks/orchestrate.md) | a standing project handed to one coordinator chat: multi-day, many stacked prs, fleets of subagents. |
| [autopilot-full](./skills/poteto-mode/playbooks/autopilot-full.md) | run independent prs to merged with one owner per pr and root verification of each merge-ready head. |
| [autopilot-stack](./skills/poteto-mode/playbooks/autopilot-stack.md) | build and verify one linear graphite stack for the operator to review and land. |
| [session pickup](./skills/poteto-mode/playbooks/session-pickup.md) | resume or take over a prior agent's in-flight work. |
| [pause safely](./skills/poteto-mode/playbooks/pause-safely.md) | suspend in-flight work cleanly so it can be resumed later. |
| [multi-phase plan](./skills/poteto-mode/playbooks/multi-phase-plan.md) | work that spans phases or stacked PRs. |
| [worktree cleanup](./skills/poteto-mode/playbooks/worktree-cleanup.md) | reclaim disk by pruning merged or abandoned worktrees and stale ios simulators, safety-gated. |
| [opening a pr](./skills/poteto-mode/playbooks/opening-a-pr.md) | commits, deslopping, unslop descriptions, and PR creation. |

</details>



when invoked it:

1. opens a todo list. the first item is reading the inline principles index in the skill.
2. matches your task to a [playbook](./skills/poteto-mode/playbooks/) and copies the steps in verbatim.
3. routes to the other skills as the steps fire.
4. publishes detailed plans, architecture designs, benchmark comparisons, and walkthroughs as native Antigravity Artifacts (`implementation_plan.md`, `walkthrough.md`, `<topic>_report.md`).
5. writes unslopped replies framed for the consumer and the maintainer, linking directly to artifacts rather than flooding chat.

the full rules and playbooks live in [`skills/poteto-mode/SKILL.md`](./skills/poteto-mode/SKILL.md).

[`/agystack`](./skills/agystack/SKILL.md) and [`/poteto-mode`](./skills/poteto-mode/SKILL.md) are also sticky modes: once entered they stay on across turns, applying themselves when a playbook matches or the task needs rigor and staying out of the way otherwise. opt out any time by saying so.

they work seamlessly with Antigravity's `/goal` (for multi-hour overnight autonomy) and `/loop` (for inner-loop metric optimization and TDD hillclimbs). you can make agents work for many hours without sacrificing rigor.

## cloud swarms (Cloud Run)

local subagents work great for up to 8 workers. but when you want massive parallel exploration, parameter sweeps, or candidate bakeoffs, agystack fans out across Google Cloud Run instead.

workers run in isolated containers, never push to git directly, and upload `patch.diff` artifacts and streaming milestones to GCS. the coordinator ranks the winning diffs so you can review and apply them locally.

set it up with [`/setup-agystack`](./skills/setup-agystack/SKILL.md) with your Google Cloud auth and run [`/cloud-swarm`](./skills/cloud-swarm/SKILL.md) to dispatch.

> [!NOTE]
> **Upgrade Note for 0.17.0:** `/swarm` is now Google Antigravity's built-in collaborative swarm skill. agystack's Cloud Run fleet skill is now `/cloud-swarm`. If upgrading via zip archive over an existing installation, remove the legacy `skills/swarm/` directory (`setup_runtime.py --doctor` will flag it if present).

### summoning cloud agents (Gemini & DeepSeek)

Cloud swarms run on Google Cloud Run with zero-friction serverless models:

```bash
# list supported cloud models and tiers
python3 skills/cloud-swarm/scripts/cloud_dispatch.py --list-models

# fan out 5 Gemini Argon agents
python3 skills/cloud-swarm/scripts/cloud_dispatch.py --tasks 5 --model gemini-4-argon

# fan out 5 DeepSeek Flash 4.1 agents
python3 skills/cloud-swarm/scripts/cloud_dispatch.py --tasks 5 --model deepseek-v4.1-flash
```

Or trigger `/cloud-swarm` right in chat:
- `/cloud-swarm 5 workers using Gemini Argon to test src/`
- `/cloud-swarm 5 workers using DeepSeek Flash to explore hypotheses`

## skills

[`/poteto-mode`](./skills/poteto-mode/SKILL.md) runs most of these for you when a step needs them (`how`, `why`, `architect`, `arena`, `cloud-swarm`, `interrogate`, `unslop`, `no-comments`, `technical-writing`, `tdd`, and the principles). the table below is for when you want one directly:



```
/how do we cancel runs? do we have an n+1 when we look up every run to cancel?
```

```
/interrogate review this pr.
```

<details>
<summary>all skills</summary>

| skill | use it when |
|---|---|
| [`/agystack`](./skills/agystack/SKILL.md) | default entry point for any non-trivial task on Antigravity (twin of poteto-mode). |
| [`/agystack-help`](./skills/agystack-help/SKILL.md) | you have a question about agystack setup, skills, playbooks, or prompts without starting edits yet. |
| [`/poteto-mode`](./skills/poteto-mode/SKILL.md) | default entry point for any non-trivial task. |
| [`/how`](./skills/how/SKILL.md) | you want a walkthrough of how a subsystem works. |
| [`/why`](./skills/why/SKILL.md) | you want to know why something was built this way. discovers available MCPs at run time and queries each evidence category in parallel (source control, issue tracker, long-form docs, real-time chat, infra observability, error tracking, analytics warehouse). |
| [`/recall`](./skills/recall/SKILL.md) | you're starting or resuming work and want your recent context on a topic rebuilt from your own chat history and the shared record, handed back as a tight current-state brief. |
| [`/blast-radius`](./skills/blast-radius/SKILL.md) | you have a small-looking change and want to know what else it could break, with the one fact it's safe because of proven by running code, not asserted. |
| [`/in-your-own-words`](./skills/in-your-own-words/SKILL.md) | you want the agent to restate goal, problem, scope, and plan before proposing or writing code. |
| [`/architect`](./skills/architect/SKILL.md) | you're about to write code that crosses a function boundary and want the caller's usage, types, and module shape settled first. |
| [`/arena`](./skills/arena/SKILL.md) | you want N parallel attempts at the same thing, then to grab the best parts of each. |
| [`/cloud-swarm`](./skills/cloud-swarm/SKILL.md) | you want N parallel workers across different slices or races in Cloud Run, then one aggregated report. |
| [`/interrogate`](./skills/interrogate/SKILL.md) | you have a diff and want several different models to try to break it, including a strict code-quality lens. |
| [`/automate-me`](./skills/automate-me/SKILL.md) | you want your own `-mode` skill, drafted from how you've actually worked. |
| [`/deslop`](./skills/deslop/SKILL.md) | you want to clean defensive code, redundant guards, and AI bloat out of diffs before commit. |
| [`/correct`](./skills/correct/SKILL.md) | an agent hit a recurring mistake and you want to harden the repo with architectural or test checks before adding prompt text. |
| [`/no-prose`](./skills/no-prose/SKILL.md) | audit unstructured agent-facing prose, replace enforceable rules with code, types, lints, and tests, and prune remaining text by blinded ablation. |
| [`/setup-agystack`](./skills/setup-agystack/SKILL.md) | you want to pick which models agystack uses per role. detects your models and writes a config rule. |
| [`/reflect`](./skills/reflect/SKILL.md) | a long task landed and you want the recipe captured as a skill edit. |
| [`/teach`](./skills/teach/SKILL.md) | you want to actually understand a change or subsystem, not just have it summarized. runs how + why and weaves one plain explanation, built up diagram by diagram. |
| [`/tdd`](./skills/tdd/SKILL.md) | you're fixing a bug and there's a cheap local test path. write the failing test first, then the fix. |
| [`/no-comments`](./skills/no-comments/SKILL.md) | strip comments before review; spawns Comment Sicko, fixes accepted findings, offers encodings for claimed constraints. |
| [`/typescript-best-practices`](./skills/typescript-best-practices/SKILL.md) | you're reading or editing typescript. grounds the type-system-discipline principle in syntax. |
| [`/figure-it-out`](./skills/figure-it-out/SKILL.md) | no bundled playbook fits. designs a rigorous, auditable playbook for the task. |
| [`/loop`](./skills/loop/SKILL.md) | you want iterative edits run against a concrete `--verify` command with reactive `schedule` wakeups until green. |
| [`/show-me-your-work`](./skills/show-me-your-work/SKILL.md) | you want a reviewable decision trail. logs decisions to a tsv you can commit. |
| [`/ketchup`](./skills/ketchup/SKILL.md) | you want a status brief under 100 words on an autonomous run or background task, with artifact links and selectable picks. |
| [`/ketchup-video`](./skills/ketchup-video/SKILL.md) | you want a `/ketchup` catch-up as a short subtitled video of slides plus the waiting calls as text under it. |
| [`/reframe`](./skills/reframe/SKILL.md) | you want the expert vocabulary and neighboring-field analogies for what you're building, then your description rewritten with them. |
| [`/create-verification-skill`](./skills/create-verification-skill/SKILL.md) | your project has no scripted way to prove app behavior. generates a project-local verify skill with a feature map, for any language or platform. |
| [`/create-formal-verification-skill`](./skills/create-formal-verification-skill/SKILL.md) | you need formal model checking (TLA+, Alloy, Dafny) for high-consequence concurrency, consensus, complex state machines, or critical parsers. |
| [`/maintain-formal-verification-skill`](./skills/maintain-formal-verification-skill/SKILL.md) | your project's formal verification model or harness has drifted from the code. diffs covered commits, updates from code, and proves with a scratch break. |
| [`/maintain-verification-skill`](./skills/maintain-verification-skill/SKILL.md) | your verify skill's feature map has drifted from the app. source wave + one live pass, at most one PR of proven corrections. |
| [`/benchmark-checklist`](./skills/benchmark-checklist/SKILL.md) | you are reporting performance numbers or speedups and want to check them against the Seven Performance Verification Questions first. |
| [`/unslop`](./skills/unslop/SKILL.md) | you're cleaning up writing. removes AI tells. |
| [`/bro`](./skills/bro/SKILL.md) | you want the last message restated in plain human language, no jargon. |
| [`/technical-writing`](./skills/technical-writing/SKILL.md) | layered doc standard (Diátaxis + Google developer style + STE + Global English) for docs, RFCs, readmes, PR descriptions, commit messages. |
| [`/statechart`](./skills/statechart/SKILL.md) | you want to check a TLA+ state model or Lean 4 proof and draw it as Mermaid diagrams with shortest bug paths or unproven gaps, or draft a labeled design sketch. |
| [`/sharpen`](./skills/sharpen/SKILL.md) | you want a deeper version of a prompt rebuilt around raw inputs, expert methods, external checks, and prototyping empirical choices. |

</details>



### examples

mostly i type [`/poteto-mode`](./skills/poteto-mode/SKILL.md) at the start of a task and let it route to a playbook. the other skills fire as the steps need them. a few i reach for directly.


<details>
<summary>all the examples</summary>

```
bug fix:           /poteto-mode this pr has a subtle bug where the scroll drifts every 750ms even
                   when idle. repro first, then fix and verify.
perf:              /poteto-mode a big list takes a second or two to load even though we virtualize.
                   run a cpu trace and tell me why.
feature:           /poteto-mode build a small feature behind a feature flag. verify it really works.
prototype:         /poteto-mode build two prototypes of the markdown renderer so we can compare.
                   spawn an agent for each.
multi-phase:       /poteto-mode open source these skills as a plugin. nothing internal leaks, work
                   in a temp dir, show me the dependency graph first.
overnight run:     /poteto-mode i'm going to bed. land the stack even if ci flakes. i want
                   everything merged by morning.
babysit:           /poteto-mode check on pr 123. anything outstanding?
visual parity:     /poteto-mode the row spacing is too tall when this flag is on. the second image
                   is correct. repro and fix until it matches.
figure it out:     /poteto-mode i'm stepping away. migrate every caller from the synchronous store
                   to the new async one, keeping behavior identical. i want to trust it was done
                   right when i'm back.
how:               /how do we cancel runs? do we have an n+1 when we look up every run to cancel?
why:               /why is this feature flag not on yet?
architect:         design this instrumentation to be high signal with no false positives. /architect
                   this first.
arena:             /arena take my prompt to the arena verbatim. i want to compare their proposals
                   with yours.
cloud-swarm:       /cloud-swarm check every package under packages/ against its check.sh. one worker per
                   package. one report.
interrogate:       /interrogate review this pr.
tdd:               /tdd implement
unslop:            can we unslop and tighten the new changes?
reflect:           /reflect that took too long. capture what we learned so the next run doesn't
                   repeat it.
no-prose:          /no-prose
show-me-your-work: /show-me-your-work keep a decision trail i can review when i'm back.
automate-me:       /automate-me
```

</details>

## the `poteto-agent` and comment-sicko subagents

agystack also ships a subagent that runs poteto's style end to end. spawn it from a parent agent via `TypeName: "poteto-agent"` ([./agents/poteto-agent.md](./agents/poteto-agent.md)). it reads [`worker.md`](./skills/poteto-mode/worker.md) and [`worker-principles.md`](./skills/poteto-mode/worker-principles.md) before doing any work (and opens [`SKILL.md`](./skills/poteto-mode/SKILL.md) only if a kickoff explicitly invokes a coordinator playbook). substituting `self` skips that read and drifts.

[`/agystack`](./skills/agystack/SKILL.md), [`/poteto-mode`](./skills/poteto-mode/SKILL.md), and `TypeName: "poteto-agent"` route through the same wrapper.

agystack also ships [comment-sicko](./agents/comment-sicko.md), a read-only comment reviewer available as `TypeName: "comment-sicko"`. usually invoke it through [`/no-comments`](./skills/no-comments/SKILL.md), not directly.

## principles

twenty-four short skills, one principle each. `poteto-mode` indexes them inline and reads that index at task start. the standalone files are there so other skills can reference a principle by name, and so the index can point at the full rule for each.

<details>
<summary>all twenty-four principles</summary>

| principle | group | rule |
|---|---|---|
| [attack-the-premise](./skills/principle-attack-the-premise/SKILL.md) | core | Ask if the premise is false, the constraint is self-imposed, or a simpler framing eliminates the work entirely. |
| [laziness-protocol](./skills/principle-laziness-protocol/SKILL.md) | core | Bias toward deletion and the smallest change that solves the problem. |
| [foundational-thinking](./skills/principle-foundational-thinking/SKILL.md) | core | Apply before writing logic: choosing core types and data structures, sequencing scaffold-vs-feature work, asking what concurrent actors share. Get the data structures right so downstream code becomes obvious. |
| [redesign-from-first-principles](./skills/principle-redesign-from-first-principles/SKILL.md) | core | Redesign as if the requirement had been a foundational assumption from day one, instead of bolting it on. |
| [subtract-before-you-add](./skills/principle-subtract-before-you-add/SKILL.md) | core | Remove dead weight, redundant validators, and stub references first, then build on the simpler base. |
| [minimize-reader-load](./skills/principle-minimize-reader-load/SKILL.md) | core | Count layers between question and answer, and hidden state in the reader's head; collapse one-caller wrappers and shrink mutable scope. |
| [outcome-oriented-execution](./skills/principle-outcome-oriented-execution/SKILL.md) | core | Apply during planned rewrites and migrations with explicit phase boundaries. Converge on the target architecture; don't preserve smooth intermediate states with throwaway compatibility code. |
| [experience-first](./skills/principle-experience-first/SKILL.md) | core | Choose user delight over implementation convenience; ship fewer polished features over more rough ones. |
| [exhaust-the-design-space](./skills/principle-exhaust-the-design-space/SKILL.md) | core | Build 2-3 competing prototypes and compare side by side before committing. |
| [build-the-lever](./skills/principle-build-the-lever/SKILL.md) | core | Apply to any non-trivial work, not just bulk work: edits, migrations, analyses, checks. Build the tool that does it or proves it (codemod, script, generator, or a skill your subagents follow) instead of working by hand. The tool is the artifact a reviewer can rerun. |
| [model-the-domain](./skills/principle-model-the-domain/SKILL.md) | architecture | Encode the domain in a structure instead of scattered conditionals. |
| [boundary-discipline](./skills/principle-boundary-discipline/SKILL.md) | architecture | Concentrate guards at system boundaries (CLI, config, network, external APIs); trust internal types and keep business logic in pure functions. |
| [type-system-discipline](./skills/principle-type-system-discipline/SKILL.md) | architecture | Make illegal states unrepresentable, brand semantic primitives, parse external data at boundaries, refuse to lie to the compiler, exhaust variants, derive from authoritative schemas. |
| [make-operations-idempotent](./skills/principle-make-operations-idempotent/SKILL.md) | architecture | Converge to the same end state regardless of partial prior runs. |
| [migrate-callers-then-delete-legacy-apis](./skills/principle-migrate-callers-then-delete-legacy-apis/SKILL.md) | architecture | Migrate callers and delete the old API in the same wave instead of preserving compatibility layers. |
| [separate-before-serializing-shared-state](./skills/principle-separate-before-serializing-shared-state/SKILL.md) | architecture | Eliminate the sharing first; serialize structurally only when one shared writer is a real invariant. |
| [prove-it-works](./skills/principle-prove-it-works/SKILL.md) | verification | Apply after completing a task, before declaring done. Verify against the real artifact (run the feature, read the actual value, inspect the diff), not a proxy, self-report, or 'it compiles.'. |
| [fix-root-causes](./skills/principle-fix-root-causes/SKILL.md) | verification | Trace each symptom to its root cause and fix it there; reproduce first, ask why until you reach it, resist nil-check guards that silence crashes. |
| [sequence-verifiable-units](./skills/principle-sequence-verifiable-units/SKILL.md) | verification | Apply to multi-step work (sweeps, migrations, runs of similar edits) and to how you stack commits and PRs. Break work into small units that each end in a verifiable state, check each before the next, and order delivery so the sequence proves itself to a reviewer. |
| [test-behavior-not-implementation](./skills/principle-test-behavior-not-implementation/SKILL.md) | verification | Test what the system does from the outside, not how it is structured internally. |
| [explain-the-number](./skills/principle-explain-the-number/SKILL.md) | verification | When reporting performance numbers or claiming speedups, name the bottleneck and physical cause rather than guessing from code. |
| [guard-the-context-window](./skills/principle-guard-the-context-window/SKILL.md) | delegation | Route bulk to subagents; keep summaries in the main thread, not raw payloads. |
| [never-block-on-the-human](./skills/principle-never-block-on-the-human/SKILL.md) | delegation | Proceed, present the result, let the human course-correct after the fact; reserve confirmation for irreversible actions. |
| [encode-lessons-in-structure](./skills/principle-encode-lessons-in-structure/SKILL.md) | meta | Encode the rule as a lint, metadata flag, runtime check, or script instead of more text. |

</details>

## why are there no planning skills?

Antigravity already has built-in planning mode and goal tracking which work great with agystack. But personally, i don't believe in over-planning. The best spec is working code. If you do want to make a plan, [`/poteto-mode`](./skills/poteto-mode/SKILL.md) covers it via the Multi-phase plan playbook.

## make it yours

`poteto-mode` is poteto's style. You may want your own variations.

Type [`/automate-me`](./skills/automate-me/SKILL.md). It mines your recent Antigravity transcripts, drafts a `<your-name>-mode` skill from how you've actually worked, and routes through agystack underneath. You keep agystack as the base and end up with your own routing skill alongside `poteto-mode`.

Models are configurable too. Type [`/setup-agystack`](./skills/setup-agystack/SKILL.md). It detects the models you have access to and writes an always-applied rule mapping each role (code, judgment, the review panels) to a model tier (`pro`, `flash`, `flash_lite`, or `inherit`). Every skill reads it and falls back to sensible defaults when the rule is absent.

## development & testing

Run the Python test suite:

Via standard library (zero external dependencies required):
```bash
python3 -m unittest discover -s tests
```

Or via pytest if installed:
```bash
pytest -q
```

Run the Bun/TypeScript test suite for poteto-mode scripts:
```bash
cd skills/poteto-mode/scripts && bun test
```

## license

[MIT License](./LICENSE) - Original pstack work Copyright (c) 2025-2026 Lauren Tan; Antigravity port Copyright (c) 2026 Joel Taroreh.

## disclaimer

This project is an independent tool and is not affiliated with, endorsed by, or sponsored by Google LLC. "Google" and "Google Antigravity" are trademarks of Google LLC.
