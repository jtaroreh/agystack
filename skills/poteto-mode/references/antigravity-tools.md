# Antigravity tool, model, and path map

agystack is built natively for Google Antigravity. Use standard Antigravity primitives for all agent actions.

## Surface Precedence Hierarchy

Always operate on the most direct, authoritative surface for the task:

1. **Filesystem Tools (`view_file`, `grep_search`, `find_by_name`)**: Ground truth for code, configs, AST, tests, and repo documentation.
2. **CLI / Runtime Tools (`run_command`)**: Test suites, API endpoints, build/server logs, process lifecycles, and exit codes.
3. **Browser Tools (`browser_subagent` / Chrome DevTools MCP)**: Strictly for live UI interaction, DOM layout, CSS styles, user events, and rendered visual screenshots.

## Tools

| Cursor / pstack legacy | Antigravity Native Tool & Argument |
| --- | --- |
| `Task` tool | `invoke_subagent` with flat parameters `TypeName`, `Role`, `Prompt`, `Model`, `Workspace` |
| `subagent_type: generalPurpose` | `TypeName: "self"` (clone of parent context and capabilities) |
| `subagent_type: "poteto-agent"` | `TypeName: "poteto-agent"` |
| `subagent_type: "Comment Sicko"` | `TypeName: "comment-sicko"` |
| `readonly: true` exploration | `TypeName: "research"` (read-only search, view, grep, and web tools) |
| `readonly: false` general work | `TypeName: "self"` or `TypeName: "poteto-agent"` |
| `run_in_background: true` | Default. Antigravity subagents and background commands run concurrently |
| Subagent workspace isolation | `Workspace: "branch"` (isolated git branch/worktree) or `Workspace: "share"` |
| `environment: "local"` | `Workspace: "inherit"` (default parent workspace) |
| Worker iteration / message passing | `send_message` with `Recipient` and `Message` |
| Parallel fan-out (Local N <= 8) | Multiple concurrent `invoke_subagent` calls in one turn (see Local fan-out) |
| Deterministic scripted sweeps | Dynamic Workflows (`/run-workflow`, `run_workflow` with `parallel()` / `pipeline()`) |
| Parallel fan-out (Cloud N > 8) | `python3 "$(find ~/.gemini/config/plugins/agystack .agents/plugins/agystack skills/cloud-swarm/scripts -name "cloud_dispatch.py" 2>/dev/null | head -1)" --manifest <manifest-json> --parallelism 16` |
| Cloud container worker | `python skills/cloud-swarm/scripts/cloud_worker.py` entrypoint in Cloud Run |
| `AskQuestion` | `ask_question` tool for interactive questions |
| Background Wake / Scheduling | `schedule` tool (one-shot timer `DurationSeconds` or recurring `CronExpression`) |
| Background processes | `run_command` (async) + `manage_task` (status/kill/input) with reactive wakeup |
| Subagent lifecycle management | `manage_subagents` with `Action: "list"`, `"kill"`, or `"kill_all"` |
| `/deslop` | Bundled natively in this plugin under `skills/deslop/SKILL.md` |
| Visual parity / UI diffs | `generate_image` / visual diffs / artifact carousels (`<!-- slide -->`) |
| Performance traces / Benchmarks | Profiling capture (`cpuprofile`, `trace`, heap snapshot) via `run_command` + `perf_report.md` |
| Scratch / temporary storage | `<appDataDir>/brain/<conversation-id>/scratch/` |
| Plans / Design documents / RFCs | Antigravity Artifacts: `<appDataDir>/brain/<conversation-id>/implementation_plan.md` |
| Verification receipts / Walkthroughs | Antigravity Artifacts: `<appDataDir>/brain/<conversation-id>/walkthrough.md` |

> [!NOTE]
> **Tool Differentiation**: `manage_subagents` manages AI subagent lifecycles (`invoke_subagent` instances), whereas `manage_task` controls background CLI OS processes (`run_command` tasks).

## Sandbox & GitHub Permission Recovery

When operating in enterprise environments with policy sandboxes, commands interact with explicit security boundaries and permission tiers.

### Antigravity `permissioned-github` Grant Schema

- **Read permissions:** `git.read`, `gh.read`
- **Write / mutation permissions:** `git.update`, `git.create`, `gh.create`, `gh.update`
- **Destructive permissions:** `git.delete`, `gh.delete`

### Recovery Invariant

When a command encounters exit code 126/127 or sandbox permission denial (`PermissionDenied`, `EACCES`, `operation not permitted by sandbox policy`):
1. **Never apologize or retry the identical command in a loop.** Policy blocks do not resolve with repeated attempts.
2. **Check if the query is investigatory and can be satisfied via native read tools.** Read-only queries against repository contents, code symbols, files, or commit logs can be satisfied using native filesystem tools (`view_file`, `find_by_name`, `grep_search`).
3. **If external mutation is required, explain the exact required permission grant or present the command.** Explicitly state the missing grant under `permissioned-github` (e.g. `gh.create` or `git.update`) or present the exact command for the human operator to run directly on the host.

## Local fan-out

For 8 or fewer independent parallel workers, verification lanes, or candidate races, use a local `invoke_subagent` fan-out rather than spinning up cloud infrastructure.

### Routing Table

| Need | Use |
| --- | --- |
| 8 or fewer independent workers, verification lanes | Local fan-out (`invoke_subagent`, multiple parallel calls in one turn) |
| Deterministic scripted sweeps across files/packages or staged reviewer-fixer loops | Dynamic Workflows (`/run-workflow`, `run_workflow` with `parallel()` / `pipeline()`) |
| Workers that talk to each other on a shared message board | Native `/swarm` (all plans, opt-in; never invoke unprompted outside `/swarm`) |
| More than 8 workers, headless, patch harvest from GCS | `/cloud-swarm` (Cloud Run) |

### Recipe

1. **Batch Spawn:** Dispatch all workers as concurrent `invoke_subagent` calls in one turn with flat parameters `TypeName: "poteto-agent"` (or `"self"`), `Role: "Worker (<slice>)"`, `Workspace: "branch"`, and the model resolved from `swarm workers` in `~/.gemini/config/plugins/agystack/agystack-models.md` (default: `flash`).
2. **Standalone Brief, SHAs, and Measurement Method:** Give each writing worker its own writable workspace (`Workspace: "branch"`). Every brief stands alone with goal, scope, exact slice or race arm, verification command, and report format (`PASS`, `ISSUES`, or `BLOCKED` with evidence). A worker proving a defect lists every provable issue, not only the first. When workers verify or measure commits, name the exact SHAs in each brief, and for measurements also name the method, including sample count, what one sample is, and execution order. Require every worker to echo both in its `send_message` result.
3. **Mandatory Reporting Contract:** In each worker's prompt, provide `{PARENT_CONVERSATION_ID}` and mandate that upon completing work and verification, the worker MUST invoke `send_message` with `Recipient: "{PARENT_CONVERSATION_ID}"` and its findings and status.
4. **Reactive Watchdog Protocol:**
   - Arm a single unconditional watchdog deadline: `schedule(DurationSeconds: 300..600, Prompt="Watchdog: local fan-out timed out", TimerCondition: "never")`.
   - Yield the coordinator turn immediately with ZERO tool calls (`tool_calls: []`).
   - On each `send_message` arrival, process results and yield immediately with ZERO tool calls while workers remain active.
   - When all workers complete, cancel the watchdog timer via `manage_task(Action: "kill", TaskId: <timer_task_id>)`.
   - See Rule 4 in `rules/AGENTS.md` for full reactive wakeup and watchdog requirements.
5. **Aggregation, `N-1` Dropout Rule, and Echo Gate:**
   - If a worker drops out or fails to report before the watchdog deadline (`manage_subagents(Action: "list")`), proceed with `N-1` and record the dropout explicitly.
   - Drop any result that omits the exact SHAs or measurement method named in its brief, and respawn that worker once. After a second miss, record a gap. A gap never counts as a pass.
   - For coverage sweeps, every required slice needs a result. For races, apply the selection rule declared up front (`first pass`, `rank all`, or `best-of`), verify winning candidates sequentially, and never paste raw worker dumps or bulk-merge candidate diffs.

## Parallel Cloud Agent Execution (Cloud Run Runtime)

When running massive swarms (N > 8) or when Cloud Run runtime is configured, agystack uses Google Cloud Run Jobs for serverless parallel execution.

### Runtime Profile and Cost Model

- **On-Demand Batch Runner Only:** Cloud Run does not run continuously and is never an always-on server. Containers spin up strictly on demand.
- **Zero Idle Cost:** Costs $0 when idle. Charges apply only to active container execution seconds during a swarm job.
- **Local Daily Work:** Daily tasks (pair programming, routine edits, bug fixes, refactoring, code reviews via `/interrogate`, and local subagents) always run locally on your machine.
- **Explicit Swarm Trigger:** Cloud Run only spins up containers when you explicitly trigger `/cloud-swarm` (or ask to swarm a task across many parallel workers).

### Architecture

1. **Coordinator:** Generates task briefs into a JSON manifest and invokes `cloud_dispatch.py` via dynamic discovery.
2. **Cloud Run Job:** Spawns up to 100+ container tasks concurrently across Google Cloud compute.
3. **Container Instances:** Each instance executes `cloud_worker.py`, index-matched to its `CLOUD_RUN_TASK_INDEX`.
4. **Zero-Push Patch Delivery:** Worker clones, executes task, uploads score.json and patch.diff if verified PASS under zero-push architecture.
5. **Aggregation:** The dispatcher aggregates container logs and outputs a structured execution report.

### Runtime Configuration (`agystack-runtime.json`)

Saved at `~/.gemini/config/plugins/agystack/agystack-runtime.json` or `.agents/plugins/agystack/agystack-runtime.json`:

```json
{
  "runtime": "cloud-run",
  "project_id": "my-gcp-project",
  "region": "us-central1",
  "job_name": "agystack-swarm-worker",
  "image": "us-central1-docker.pkg.dev/my-gcp-project/agystack/worker:latest",
  "parallelism": 16,
  "model": "gemini-3.8-flash"
}
```

### Credentials & Security

- `GH_TOKEN`: Automatically retrieved from local GitHub CLI (`gh auth token`) and passed to Cloud Run Job environment.
- `GEMINI_API_KEY`: Sourced from environment and forwarded to container workers for SDK initialization.
- All tokens are redacted from dry-run displays and error logs.

## Antigravity Native Artifacts

Antigravity stores native artifacts under `<appDataDir>/brain/<conversation-id>/`.

**Path binding:**
- `<appDataDir>` binds to the environment's `App Data Directory` (e.g. `~/.gemini/antigravity` in AGY 2.0 or `~/.gemini/antigravity-ide` in IDE).
- `<conversation-id>` binds to the active `Conversation ID`.
- `<appDataDir>/brain/<conversation-id>/` resolves directly to the session's `Artifact Directory Path`.

Antigravity 2.13.0 introduces a dedicated Scratch Files sidebar section, automatically hiding `<appDataDir>/brain/<conversation-id>/scratch/` (scratch scripts, temporary data files, raw logs) from the primary artifacts list to keep user-facing deliverables clean. It also includes a virtualized data viewer for large tabular artifacts like `decisions.tsv` and `results.tsv`, enabling smooth interactive sorting, filtering, and inspection of execution trails.

Pass `ArtifactMetadata` as an argument to the `write_to_file` tool call when creating or updating artifacts:
`ArtifactMetadata: { Summary: "...", UserFacing: true, RequestFeedback: true|false }`

### Standard Artifact Types

1. **Implementation Plan (`implementation_plan.md`)**:
   - Path: `<appDataDir>/brain/<conversation-id>/implementation_plan.md`
   - Purpose: Detailed design document, component changes (`[MODIFY]`, `[NEW]`, `[DELETE]`), user review items, and verification plan.
   - Metadata: `ArtifactMetadata: { Summary: "...", UserFacing: true, RequestFeedback: true }` when awaiting user approval.
2. **Walkthrough (`walkthrough.md`)**:
   - Path: `<appDataDir>/brain/<conversation-id>/walkthrough.md`
   - Purpose: End-of-task verification proof, changes completed, tests executed, and visual receipts.
3. **Domain Reports & Deliverables**:
   - Investigation reports: `investigation_report.md` or `<subsystem>_investigation.md`
   - Architecture specs & ADRs: `architecture_design.md` or `design_sketch.md`
   - Performance & benchmarks: `perf_report.md` or `hillclimb_report.md`
   - Runtime & trace forensics: `forensics_report.md`
   - Decision trail: `decisions.tsv` paired with a human-readable `decision_trail.md`
   - Multi-phase plans: `multi_phase_plan.md`

### Rich Formatting Capabilities

- **GitHub Alerts**: Use `> [!NOTE]`, `> [!TIP]`, `> [!IMPORTANT]`, `> [!WARNING]`, and `> [!CAUTION]`.
- **Mermaid Diagrams**: Fenced code blocks with `mermaid` language tag for state machines, architectures, and flows.
- **Carousels**: Four backticks with `carousel` language identifier and `<!-- slide -->` separators for side-by-side or sequential comparisons.
- **File Links**: Always use clickable GitHub markdown links with `file://` scheme and basenames (e.g. `[server.ts](file:///path/to/server.ts#L10-L25)`).
- **Media Embedding**: Copy any screenshot, trace plot, or video into `<appDataDir>/brain/<conversation-id>/` first, then embed using `![caption](/absolute/path/to/media.png)`. DOM snapshots, screenshot carousels, and console assertions are the primary verification receipts. Video recording is an optional enhancement for complex motion.
- **LaTeX Math**: Use KaTeX syntax (`\$` for literal dollars, `\(...\)` for inline math, `\[...\]` for display math).

### Chat Pointer Discipline

When creating or updating an artifact:
- **Do NOT dump the full artifact contents in the chat message.**
- Point to the artifact using a markdown link with its basename (`[implementation_plan.md](file:///path)`).
- Provide a crisp, unslopped summary of key decisions, trade-offs, or open questions requiring human input.

## Verification Harness Matrix

Every playbook completion requires concrete proof on the real target surface before declaring done. Never rely on simulated output or self-report.

| Test Surface | Antigravity Tooling & Primitives | Artifact & Evidence Receipt | Key Invariants |
| --- | --- | --- | --- |
| **Automated test suites** | `run_command` (`bun test`, `cargo test`, `pytest`, `vitest`, `go test`) | Embed stdout/stderr exit codes and test run stats in `walkthrough.md` | Run real test runner commands against workspace code; do not mock or skip tests. |
| **CLI / TUI interactive** | `run_command` (async background) + `manage_task` (`send_input`, `status`, `kill`) | Capture interactive terminal logs and exit codes in `walkthrough.md` | Verify interactive prompts, ANSI escapes, signals, and exit statuses end-to-end. |
| **Web UI / Browser** | Chrome DevTools MCP (`browser_subagent`) and application feature maps (`.agents/skills/verify-<app>/features/`) | Save DOM snapshots, console logs, and screenshots into `<appDataDir>/brain/<conversation-id>/` | Probe live server over CDP or HTTP; confirm layout, navigation, and console error absence. Generic driver is built-in; leverage comes from the app feature map. |
| **Visual parity** | `generate_image` / visual diffs / screenshot captures | Carousel slides (`carousel` code blocks with `<!-- slide -->`) in `walkthrough.md` | Side-by-side before/after comparison with 0 pixel drift or deliberate design delta. |
| **Performance traces** | Profiling capture (`cpuprofile`, `trace`, `spindump`, heap snapshot) via `run_command` | Dedicated `perf_report.md` artifact with flamegraph/metric delta tables | Measure against baseline; log before/after timing and resource deltas. |
| **Verification receipts** | `write_to_file` with `ArtifactMetadata` | `walkthrough.md` artifact at `<appDataDir>/brain/<conversation-id>/walkthrough.md` | Required for all completed multi-step work before handoff. |

## Models

Antigravity subagents and Dynamic Workflows use native model tiers (`inherit`, `pro`, `flash`, `flash_lite`), while `/cloud-swarm` and native `/swarm` accept concrete model identifiers and effort suffixes.

### Universal `invoke_subagent` Tiers

- `inherit` (Inherits the active parent model, such as `Gemini 4 Neon`, `Gemini 4 Carbon`, `Gemini 4 Hydrogen`, or `Orchestrator`)
- `pro` (High-capability tier: deep reasoning, complex architecture, and hard tasks)
- `flash` (Balanced fast tier: fast exploration, standard implementation, and high-volume checks)
- `flash_lite` (Lightweight tier: fast mechanical scans and lookups)

### Flagship Antigravity Models & Gemini 4 Effort Suffixes

Per Google Antigravity's model catalog (`https://antigravity.google/docs/models.md`), `agystack-models.md` supports Gemini 4 family identifiers with optional `-low`, `-medium`, `-high`, or `-xhigh` effort suffixes:

- **Gemini 4 Neon** (`gemini-4-neon-{low,medium,high,xhigh}`, up to 512K context): Flagship reasoning and coding model on paid Google AI Pro, Google AI Ultra, and Gemini Enterprise.
- **Gemini 4 Carbon** (`gemini-4-carbon-{low,medium,high}`): Frontier reasoning and systems engineering model included on paid Google AI Pro, Google AI Ultra, and Gemini Enterprise.
- **Gemini 4 Hydrogen** (`gemini-4-hydrogen-{low,medium,high,xhigh}`): Fast default model available on all plans (Free, Plus, Pro, Ultra, Enterprise).
- **Gemini 4 Helium** (`gemini-4-helium-{low,medium,high,xhigh}`): Explicit `invoke_subagent` model family mapping to `Gemini Helium ({Low,Medium,High,XHigh})` display names (`/cloud-swarm` Vertex AI support is unverified).
- **Orchestrator** (`gemini-pro-orchestrator`): Model selector mode (Pro, Ultra, Enterprise) pairing a frontier planner (`Gemini 4 Neon`, `Gemini 4 Carbon`, or `Claude Opus 5.5`; Enterprise pairs `Gemini 4 Carbon` High with `Gemini 4 Hydrogen` High) with a faster executor (`Gemini 4 Hydrogen` or `Claude Sonnet 5.5`) inside one conversation.
- **Claude Opus 5.5 (thinking)** and **Claude Sonnet 5.5 (thinking)**: Partner reasoning models available on non-trial paid plans.
- **Deprecated models (leaving November 30, 2026)**: `Gemini 3.8 Flash`, `Gemini 4 Argon`, `Claude 4.6`, and `GPT-OSS-120b`. `setup_runtime.py`, `cloud_dispatch.py`, and `cloud_worker.py` retain backward-compatible alias normalization for legacy strings (`gemini-4-argon-*`, `gemini-3.8-flash-*`) so existing configs keep working.

### Cross-Surface Boundary Translation

Because each execution surface enforces its own schema, model identifiers configured in `agystack-models.md` translate deterministically at each tool boundary (`setup_runtime.normalize_model_for_surface`):

| Configured `agystack-models.md` Entry | `invoke_subagent` (`Model` enum) | `/cloud-swarm` (Vertex AI / AI Studio) | Native `swarm` |
| --- | --- | --- | --- |
| `inherit` / `auto` | `inherit` | Active parent base model or default | `inherit` |
| `pro` / `gemini-4-neon` / `gemini-4-neon-{low,medium,high,xhigh}` | `pro` | `gemini-3.1-pro` / `gemini-4-neon` (suffix stripped) | `gemini-4-neon-high` (or exact suffixed ID) |
| `gemini-4-carbon` / `gemini-4-carbon-{low,medium,high}` | `pro` | `gemini-4-carbon` (suffix stripped) | `gemini-4-carbon-high` (or exact suffixed ID) |
| `flash` / `gemini-4-hydrogen` / `gemini-4-hydrogen-{low,medium,high,xhigh}` | `flash` | `gemini-3.8-flash` / `gemini-4-hydrogen` (suffix stripped) | `gemini-4-hydrogen-medium` (or exact suffixed ID) |
| `gemini-4-helium` / `gemini-4-helium-{low,medium,high,xhigh}` | `Gemini Helium ({Low,Medium,High,XHigh})` | Unverified | Unverified |
| `gemini-4-argon` / `gemini-4-argon-{low,medium,high}` (legacy; Nov 30, 2026) | `inherit` | `gemini-4-argon` (suffix stripped) | `gemini-4-argon-high` (or exact suffixed ID) |
| `gemini-3.8-flash` / `gemini-3.8-flash-high` (legacy; Nov 30, 2026) | `flash` | `gemini-3.8-flash` (suffix stripped) | `gemini-3.8-flash-high` |
| `flash_lite` / `gemini-3.1-flash-lite` | `flash_lite` | `gemini-3.1-flash-lite` | `gemini-3.1-flash-lite` |
| `orchestrator` / `gemini-pro-orchestrator*` | `inherit` | Active parent base model or default | `gemini-pro-orchestrator-g1-pro` (or exact ID) |

Explicit `invoke_subagent` display names (`Gemini {Helium,Hydrogen,Neon} ({Low,Medium,High,XHigh})`, `Gemini Carbon ({Low,Medium,High})`, and `Orchestrator ({Neon,Carbon})`) pass through verbatim when written directly in `agystack-models.md`. Except for `gemini-4-helium-*` (which maps to `Gemini Helium (...)`), slug entries stay on universal tiers (`pro`, `inherit`, `flash`, `flash_lite`) for cross-build compatibility. Because Neon, Carbon, and Orchestrator display names are build-dependent (and Carbon and Orchestrator execution remains unverified in live transcripts), `pre_tool_subagent_model.py` appends a universal fallback tier (`"pro"` or `"inherit"`) when denying for those labels.

### Quota / Single-Tier Fallback

If an account only has access to a single model tier (such as Gemini 4 Hydrogen) or encounters HTTP 429 `RESOURCE_EXHAUSTED` when spawning a `pro` or `flash` subagent via `invoke_subagent`, fall back immediately to `Model: "inherit"` so all subagents and multi-reviewer panel slots complete on the active session model without dropping coverage.

| Role / Intent | Antigravity Model Tier |
| --- | --- |
| Primary reasoning / difficult tasks | `inherit` (runs on your active chat model, e.g. Gemini 4 Neon, Gemini 4 Carbon, or Orchestrator) |
| Fast mechanical scanning / exploration | `flash` or `flash_lite` (or `gemini-4-hydrogen-medium`) |
| Deep judgment, prose, architecture | `inherit` or `pro` (or `gemini-4-neon-xhigh`, `gemini-4-carbon-high`) |
| Multi-model review panels | Diverse combination across `inherit`, `flash`, and `pro` (or Neon, Carbon, Hydrogen) |

Read per-role overrides from `~/.gemini/config/plugins/agystack/agystack-models.md` (or `.agents/plugins/agystack/agystack-models.md`). If a line is missing, use the defaults above.

Keep panels diverse across available tiers (`inherit`, `flash`, `pro`). One subagent runs per list entry.

## Antigravity Slash Commands & Multi-Agent Capabilities

### User-Facing Slash Commands vs Programmatic Primitives

There is a strict boundary between user-facing slash commands and programmatic agent tool primitives:
- **User-Facing Slash Commands (`/run-workflow`, `/swarm`, `/boost`, `/teamwork`, `/interrogate`, etc.)**: UI shortcuts entered directly by human users into the Antigravity chat prompt. Agents cannot execute slash commands as tool calls; agents recommend or suggest that the user invoke slash commands when appropriate, or initiate the underlying programmatic workflows.
- **Programmatic Primitives (`invoke_subagent`, `run_workflow`, `run_command`, `schedule`, `ask_question`)**: Callable tool primitives executed by agents within tool execution turns. Automated multi-agent workflows, code reviews, and background tasks are implemented programmatically using these tools.

| Capability | Plan | Best For | Mechanics |
| --- | --- | --- | --- |
| **Orchestrator** (model mode) | Pro, Ultra, Enterprise | Day-to-day feature, bug fix, and refactor in one conversation | Frontier planner (`Gemini 4 Neon`/`Carbon`/`Claude Opus 5.5`; Enterprise pairs `Gemini 4 Carbon` High + `Gemini 4 Hydrogen` High) plans and reviews; faster executor (`Gemini 4 Hydrogen`/`Claude Sonnet 5.5`) runs tools and edits. |
| **Subagents (`invoke_subagent`)** | All plans | Focused background delegation (`<= 8` workers, code delegates, review panels) | Flat parameters (`TypeName`, `Role`, `Prompt`, `Model`, `Workspace`); emit multiple concurrent calls in one turn for local fan-out. |
| **Dynamic Workflows (`/run-workflow`, `run_workflow`)** | All plans | Predictable scripted fan-out across many files/packages or staged reviewer-fixer loops | Agent writes and runs a short Python script using `agent()`, `parallel()`, `pipeline()`, `phase()`, `log()`, JSON `schema`, `workspace`, `model`, and `type_name`. |
| **Swarm (`/swarm`)** | All plans | Broad tasks dividing cleanly across independent files, packages, or tracks with peer coordination | Coordinator splits work across named workers, `@verifier`, and `@monitor` on one shared live message board (`@mentions`). Never invoke the native `swarm` tool unprompted outside `/swarm`. |
| **Cloud Swarm (`/cloud-swarm`)** | GCP / Cloud Run | Headless batch sweeps with `> 8` workers and GCS patch harvesting | On-demand Cloud Run Jobs via `cloud_dispatch.py` and `cloud_worker.py` (`$0` when idle). |
| **Boost (`/boost`)** | Paid plans | Hard rather than broad problems (tough bugs, race conditions, algorithms) | Iterative deep-reasoning pipeline (`Orchestrator` -> `DeepCoder`/`DeepInvestigator`) where workers implement, challenge, fix, and re-verify. |
| **Teamwork (`/teamwork`)** | Paid plans | Long-horizon multi-milestone projects (repo migrations, simulations, formal proofs) | Starts with a Phase 1 scoping interview, then runs `Sentinel`, `Project Orchestrator`, `Workers`, and `Critic`/`Challenger`/`Auditor`/`Success Auditor` gates in `~/teamwork_projects/{PROJECT_NAME}`. |

### Antigravity Python SDK (`google-antigravity`)

For programmatic agent harnesses or eval runners built on the `google-antigravity` Python SDK:
- Configure local sessions with `LocalAgentConfig`, `CapabilitiesConfig`, `SubagentConfig`, `skills_paths`, and `BuiltinTools`.
- Point `skills_paths` at this plugin's `skills/` directory to load agystack skills deterministically inside SDK-driven agents.

### agystack Skills vs Native Platform Modes

agystack skills (`/interrogate`, `/arena`, `/architect`, `/cloud-swarm`) build directly on Antigravity's programmatic primitives (`invoke_subagent`, `run_workflow`, `run_command`, `schedule`, Brain Artifacts). They orchestrate independent subagents across isolated context windows, diverse model tiers (`pro`, `flash`, `inherit`), and segregated workspaces (`Workspace: "branch"` or Cloud Run containers) with automated verification and synthesis.

## Paths

| Artifact / Config | Antigravity Path |
| --- | --- |
| Role models configuration | `~/.gemini/config/plugins/agystack/agystack-models.md` |
| Runtime execution config | `~/.gemini/config/plugins/agystack/agystack-runtime.json` |
| Agent conversation transcripts | `<appDataDir>/brain/<conversation-id>/.system_generated/logs/transcript.jsonl` (discovered across `~/.gemini/antigravity/brain/` and `~/.gemini/antigravity-ide/brain/`) |
| Session artifacts | `<appDataDir>/brain/<conversation-id>/` |
| Cloud worker scripts | `skills/cloud-swarm/scripts/` |
| Project-local skills | `.agents/skills/` in the project, or this plugin's `skills/` |
| User global skills | `~/.gemini/config/skills/` or `~/.gemini/config/plugins/agystack/skills/` |

## Custom agents in this plugin

- `poteto-agent`: code-writing delegates inside a playbook. Reads [`worker.md`](../worker.md) and [`worker-principles.md`](../worker-principles.md) first (opening [`SKILL.md`](../SKILL.md) only if a kickoff explicitly invokes a playbook).
- `comment-sicko`: read-only comment review. Spawned by `/no-comments`.

## Subagent Execution Policy

agystack enforces strict separation between coordinator planning and subagent code execution:

1. **Mandatory Subagent Delegation for Code Writes:** Delegate all non-trivial code modifications, feature implementations, bug fixes, and refactoring to a subagent (`invoke_subagent` with `TypeName: "poteto-agent"` or configured role model) in an isolated context window. The parent agent operates as coordinator: planning, reviewing the subagent's diffs, running verification, and communicating with the user using unslopped prose. Pass purely technical specs, interfaces, and test criteria to the subagent so its context remains unburdened by conversational prose guidelines. A subagent already running as a delegate, or executing in an environment where subagent spawning is disallowed (such as `allow_subagents=False` in cloud workers or subagents without nesting tools), satisfies this invariant by executing and owning the diff directly.
2. **Iterative Worker Loops vs Fresh Spawns:** Use `send_message` for tight iterative worker loops on sequential adjustments to preserve active worker context and avoid re-reading repository state. Reserve fresh subagent spawns for distinct phase boundaries or clean units of work.
3. **Mandatory Subagent Fan-Out:** Call `invoke_subagent` for:
   - **Adversarial Code Review (`/interrogate`):** Dispatch concurrent reviewers across distinct model tiers (`pro`, `flash`, `inherit`). In-context persona emulation is strictly prohibited.
   - **Design & Candidate Bakeoffs (`/arena`):** Dispatch parallel subagents in isolated workspaces or scratch paths.
   - **Large Payload Sweeps (`/cloud-swarm`):** Offload wide search matrices or multi-slice tests to subagents to guard the main context window.
   - **Blinded Behavioral Evals (`/eval`):** Run candidate tasks blindly through isolated subagents.
   - **Cross-Model Trail Audits (`/show-me-your-work`):** Dispatch an independent subagent on a different model tier before closing.

### Subagent Lifecycle & Cancellation Safeguards

- **Reactive Wakeup:** Antigravity subagents run in isolated background sessions and wake the coordinator reactively when they call `send_message`. Never run busy-wait polling loops (`manage_subagents(list)` every few seconds) or tail child transcripts while waiting.
- **Mechanical Turn Yielding:** Immediately after dispatching local subagents, yield the turn by outputting a progress message with ZERO tool calls (`tool_calls: []`). Emitting any tool call immediately re-invokes the coordinator turn and breaks sleep.
- **Global Watchdog Deadline:** Multi-worker fan-outs MUST arm a single unconditional watchdog deadline timer before yielding:
  `schedule(DurationSeconds: 300..600, Prompt="Watchdog: subagents timed out", TimerCondition: "never")`
  Because `TimerCondition: "never"` is used, incremental completions wake the coordinator reactively without cancelling the timer. Once all workers arrive, cancel the active watchdog timer via `manage_task(Action: "kill", TaskId: <timer_task_id>)`.
- **Timeout Diagnosis:** Call `manage_subagents(Action: "list")` ONLY when the watchdog timer fires or an explicit error occurs. Child transcripts may only be read for post-mortem diagnostics, never while waiting.
- **State-Aware Inspection:** Before calling `manage_subagents(kill)`, inspect `state` and `stateDetail`. If `state` is `running` and `stateDetail` shows an active tool execution (like test runs or compilation), do not kill.
- **Local Verification Before Teardown:** In candidate races (`/arena`, `/cloud-swarm`, local fan-out), verify the winning candidate's patch locally before tearing down surviving runners.
- **Phase-Boundary Teardown:** Restrict cancellations strictly to phase transitions (Synthesis or Abort).
- **Subagent Context Guard Invariant:** `inheritCustomizations: false` is recommended for dedicated background worker agents (e.g. `comment-sicko` or ephemeral task delegates) to guard child context windows against injecting 50+ unrelated global skills and coordinator rules (`rules/AGENTS.md`), while the primary chat coordinator agent maintains access to skills. The coordinator passes pure technical specs, signatures, and test commands directly in the dispatch prompt.
