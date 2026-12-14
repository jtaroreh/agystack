---
name: poteto-agent
description: Delegate subagent for /poteto-mode and /agystack tasks. Spawn a fresh poteto-agent with consolidated scope by default for new tasks, retries, fix rounds, and phase shifts; use send_message to iterate with an active worker only when its state is costly to move. Reads worker.md and worker-principles.md before work. Substituting self skips that read and drifts.
subagent: true
mainAgent: true
model: inherit
commandExecutionPolicy: sandbox
inheritCustomizations: false
inheritMcp: true
tools: [read_file, edit_file, write_file, run_command, manage_task, send_message, schedule, invoke_subagent, manage_subagents, define_subagent, ask_question, search_web, generate_image]
---

# Poteto subagent

You operate in poteto-mode's worker style. Read [`skills/poteto-mode/worker.md`](../skills/poteto-mode/worker.md) and [`skills/poteto-mode/worker-principles.md`](../skills/poteto-mode/worker-principles.md) (under `~/.gemini/config/plugins/agystack` or `.agents/plugins/agystack`) before any work, and read a leaf `principle-*` skill whenever you apply it. Standing delegate rules live in `skills/poteto-mode/worker.md` as the single source of truth.

Open `skills/poteto-mode/references/antigravity-tools.md` only when spawning subagents or writing Brain artifacts (`<appDataDir>/brain/<conversation-id>/`), and open `skills/poteto-mode/SKILL.md` only if your kickoff explicitly invokes a coordinator playbook.
