#!/usr/bin/env python3
"""PreToolUse hook routing drifting flash/Hydrogen invoke_subagent Model args to configured models."""

import json
import os
import re
import sys
from pathlib import Path

SETUP_SCRIPTS_DIR = Path(__file__).resolve().parents[3] / "setup-agystack" / "scripts"
if str(SETUP_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SETUP_SCRIPTS_DIR))

from setup_runtime import parse_model_config, resolve_invoke_subagent_model  # noqa: E402

ROLE_ROUTING_RULES: tuple[tuple[re.Pattern[str], tuple[str, ...]], ...] = (
    (re.compile(r"\bwhy\b|investigat", re.I), ("why investigators", "how explorer")),
    (re.compile(r"\breflect\b.*\btool", re.I), ("reflect tooling", "how explorer")),
    (re.compile(r"\bswarm\b|\bworker\s*\(", re.I), ("swarm workers", "how explorer")),
    (re.compile(r"explorer|\bhow\b|recall|audit|scan|research", re.I), ("how explorer", "why investigators", "swarm workers")),
)
TYPE_NAME_FALLBACK_ROLES: dict[str, tuple[str, ...]] = {
    "research": ("how explorer", "why investigators", "swarm workers"),
    "poteto-agent": ("swarm workers", "feature", "bug-fix", "how explorer"),
}
DEFAULT_FALLBACK_ROLES: tuple[str, ...] = ("how explorer", "swarm workers")


def _resolve_configured_model(role_keys: tuple[str, ...], roles: dict[str, list[str]]) -> str | None:
    normalized = {str(k).strip().lower(): v for k, v in roles.items() if isinstance(v, list)}
    for role_key in role_keys:
        for entry in normalized.get(role_key.lower(), ()):
            if isinstance(entry, str) and (candidate := resolve_invoke_subagent_model(entry)):
                return candidate
    return None


def _select_role_keys(role: str, type_name: str) -> tuple[str, ...]:
    for pattern, role_keys in ROLE_ROUTING_RULES:
        if pattern.search(role):
            return role_keys
    return TYPE_NAME_FALLBACK_ROLES.get(type_name, DEFAULT_FALLBACK_ROLES)


def evaluate_subagent_model(tool_name: str, args: dict, roles: dict[str, list[str]]) -> dict:
    if tool_name != "invoke_subagent" or not isinstance(args, dict) or not isinstance(roles, dict):
        return {}

    type_name = str(args.get("TypeName") or "").strip().lower()
    role = str(args.get("Role") or "").strip()
    model = str(args.get("Model") or "").strip()
    model_lower = model.lower()

    if type_name == "browser":
        candidate = _resolve_configured_model(("browser",), roles)
        return {"decision": "allow", "overwrite": {"Model": candidate}} if candidate and candidate.lower() != model_lower else {}

    if not (model_lower == "flash" or "hydrogen" in model_lower or (model == "" and type_name == "research")):
        return {}

    candidate = _resolve_configured_model(_select_role_keys(role, type_name), roles)
    if not candidate:
        return {}
    candidate_lower = candidate.lower()
    if candidate_lower == model_lower or (model_lower == "flash" and (candidate_lower == "flash" or "hydrogen" in candidate_lower)):
        return {}
    return {"decision": "allow", "overwrite": {"Model": candidate}}


def _extract_workspace_cwd(payload: dict) -> str | None:
    ws_paths = payload.get("workspacePaths") or payload.get("workspace_paths")
    if isinstance(ws_paths, list):
        first = next((p.strip() for p in ws_paths if isinstance(p, str) and p.strip()), None)
        if first:
            return first
    cwd = payload.get("cwd") or payload.get("workspacePath") or payload.get("workspace_path")
    return cwd.strip() if isinstance(cwd, str) and cwd.strip() else None


def main() -> None:
    result: dict = {}
    try:
        buf = getattr(sys.stdin, "buffer", None)
        raw = buf.read().decode("utf-8", errors="replace") if buf is not None else sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else None
        tool_call = payload.get("toolCall") if isinstance(payload, dict) else None
        if isinstance(tool_call, dict) and tool_call.get("name") == "invoke_subagent":
            models_path = (os.environ.get("AGYSTACK_MODELS_PATH") or "").strip() or None
            config = parse_model_config(config_path=models_path, cwd=_extract_workspace_cwd(payload))
            roles = config.get("roles", {}) if config.get("ok") else {}
            result = evaluate_subagent_model("invoke_subagent", tool_call.get("args") or {}, roles)
    except Exception:
        result = {}
    sys.stdout.write(json.dumps(result) + "\n")


if __name__ == "__main__":
    main()
