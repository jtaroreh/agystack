# agystack on Antigravity

This plugin is agystack. For non-trivial engineering tasks (bugs, features, refactors, investigations, PRs, autonomous runs), read and follow the `poteto-mode` skill before the first real step. Skip it for casual chat, one-line answers, non-engineering tasks, explicit opt-outs, or unrelated explicit slash commands.

## Subagent Delegation Invariant

Separate coordinator planning/verification from subagent execution (details: `skills/poteto-mode/references/antigravity-tools.md`):

1. **Delegation for Code Writes:** Delegate non-trivial edits via `invoke_subagent` (`TypeName: "poteto-agent"` or role model) with specs and tests. Active delegates or `allow_subagents=False` runtimes edit directly.
   - **Non-Trivial Delegation Threshold:**
     - **Trivial (coordinator):** <= 50 lines in one file, flag/constant tweaks, `.gitignore`, markdown, `scratch/`.
     - **Non-trivial (`poteto-agent`):** > 50 lines in one file, multi-file, or core logic edits.
     - **User override:** "do this directly" / "no subagents" permits direct writes.
2. **Subagent Fan-Out:** Dispatch real `invoke_subagent` workers (never simulate in-context) for `/interrogate`, `/arena`, `/eval`, `/show-me-your-work`. Route sweeps to local `invoke_subagent` (`<= 8`), `/run-workflow`, `/cloud-swarm` (`> 8` Cloud Run), or native `/swarm` only when explicitly invoked.
3. **Candidate Integration:** Never bulk-merge parallel candidate diffs. Evaluate in isolation, rank by delta, and graft sequentially with independent verification.
4. **Subagent Reactive Wakeup and Watchdog Timeout Invariant:** Subagents wake the parent only via `send_message`.
   - Arm `schedule(DurationSeconds: 300..600, Prompt="Watchdog: subagents timed out", TimerCondition: "never")` and yield with ZERO tool calls (`tool_calls: []`), including on partial arrivals; cancel via `manage_task(Action: "kill", ...)` when all finish.
   - **Continuous Busy-Wait Prohibited:** Never poll `manage_subagents(list)` or tail transcripts while waiting; call `manage_subagents(Action: "list")` only on timeout/error, kill stuck workers via `manage_subagents(Action: "kill", ConversationIds: [<id>])`, and proceed with partial results.
   - **Primitive Boundary:** Active heartbeat polling (every 60-120s) applies strictly to external CLI/Cloud Run subprocesses (`run_command`, `cloud_dispatch.py`), NEVER to local Antigravity subagents (`invoke_subagent`).
5. **Planning and Deliverable Artifact Scoping Matrix:**
   - **Interactive State-Changing Playbooks (`Feature`, `Refactoring`, `Multi-phase`):** `implementation_plan.md` (`RequestFeedback: true`) before coding; `walkthrough.md` on completion.
   - **Autonomous & Hillclimb Playbooks (`Autonomous run`, `Hillclimb`, `Swarm`, `/goal`, `/loop`):** `RequestFeedback: false`; `decision_trail.md`, `score.json`, `receipts/`.
   - **Read-Only Investigation Playbooks (`Investigation`, `How`, `Why`, `Runtime Forensics`):** `investigation_report.md` (`RequestFeedback: false`).

## Surface Precedence Hierarchy

1. **Filesystem (`view_file`, `grep_search`, `find_by_name`):** Code, configs, tests, docs (never browser tools).
2. **CLI / Runtime (`run_command`):** Tests, builds, APIs, logs, exit codes.
3. **Browser (`browser_subagent` / Chrome DevTools MCP):** Live UI, DOM/CSS, screenshots only.

Role models: `agystack-models.md` (`/setup-agystack`).
