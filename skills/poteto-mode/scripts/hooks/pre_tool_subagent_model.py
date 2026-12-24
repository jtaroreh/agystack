#!/usr/bin/env python3
"""
Opt-in Antigravity PreToolUse hook for deny-mode subagent model routing.
Denies invoke_subagent calls whose Model omits or downgrades an explicit
agystack-models.md override for recognized explorer/investigator roles.
Outputs {} and exits 0 on all allowed or error paths.
"""

import json
import os
import re
import sys
from pathlib import Path

ROLE_ROUTING_TABLE = (
    (
        re.compile(r"\b(?:codebase|subsystem)\s+explorer\b|\btranscript\s+miner\b", re.IGNORECASE),
        None,
        "how explorer",
    ),
    (
        re.compile(r"\binvestigator\b", re.IGNORECASE),
        re.compile(
            r"\badversarial\b|\breview(?:er)?\b|\binterrogate\b|\barena\b|\bjudge\b|\baudit\b",
            re.IGNORECASE,
        ),
        "why investigators",
    ),
)

_UNIVERSAL_TIERS = frozenset({"inherit", "flash_lite", "flash", "pro"})
_EXTENDED_DISPLAY_FALLBACKS = (
    ("Gemini Neon (", '"pro" or "inherit"'),
    ("Gemini Carbon (", '"pro" or "inherit"'),
    ("Orchestrator (", '"inherit"'),
)
_EXPLICIT_MODEL_RE = re.compile(
    r"^(?:Gemini (?:(?:Helium|Hydrogen|Neon) \((?:Low|Medium|High|XHigh)\)|Carbon \((?:Low|Medium|High)\))|Orchestrator \((?:Neon|Carbon)\))$"
)
_EFFORT_DISPLAY_LABELS = {
    "low": "Low",
    "medium": "Medium",
    "high": "High",
    "xhigh": "XHigh",
}
_CANONICAL_BASE_MODELS = {
    "helium": "gemini-4-helium",
    "gemini-helium": "gemini-4-helium",
    "gemini-4-helium": "gemini-4-helium",
    "hydrogen": "gemini-4-hydrogen",
    "gemini-hydrogen": "gemini-4-hydrogen",
    "gemini-4-hydrogen": "gemini-4-hydrogen",
    "neon": "gemini-4-neon",
    "gemini-neon": "gemini-4-neon",
    "gemini-4-neon": "gemini-4-neon",
    "carbon": "gemini-4-carbon",
    "gemini-carbon": "gemini-4-carbon",
    "gemini-4-carbon": "gemini-4-carbon",
    "argon": "gemini-4-argon",
    "gemini-argon": "gemini-4-argon",
    "gemini-4-argon": "gemini-4-argon",
    "gemini-4": "gemini-4-argon",
    "flash": "gemini-3.8-flash",
    "gemini": "gemini-3.8-flash",
    "gemini-3.8-flash": "gemini-3.8-flash",
    "pro": "gemini-3.1-pro",
    "gemini-3.1-pro": "gemini-3.1-pro",
    "flash-lite": "gemini-3.1-flash-lite",
    "gemini-3.1-flash-lite": "gemini-3.1-flash-lite",
    "deepseek": "deepseek-v4.1-flash",
    "deepseek-flash": "deepseek-v4.1-flash",
    "deepseek-4.1": "deepseek-v4.1-flash",
    "deepseek-v4.1": "deepseek-v4.1-flash",
    "deepseek-4.1-flash": "deepseek-v4.1-flash",
    "deepseek-v4.1-flash": "deepseek-v4.1-flash",
    "deepseek-v4.1-flash-maas": "deepseek-v4.1-flash",
    "inherit": "inherit",
    "auto": "inherit",
    "inherit-parent": "inherit",
    "orchestrator": "inherit",
    "gemini-pro-orchestrator": "inherit",
    "gemini-pro-orchestrator-g1-pro": "inherit",
    "gemini-pro-orchestrator-neon": "inherit",
    "gemini-pro-orchestrator-carbon": "inherit",
}

_SESSION_SCOPE_RE = re.compile(
    r"(?:^|[\s\"'<>])/(?:agystack|poteto-mode|how|why|recall|architect|arena|interrogate|loop|figure-it-out|correct|setup-agystack)(?![\w-])"
    r"|poteto-mode/SKILL\.md"
    r"|skills/(?:how|why|recall)/SKILL\.md"
)
_QUOTA_ERROR_RE = re.compile(
    r"HTTP\s*429|[\"']status[\"']\s*:\s*429|RESOURCE_EXHAUSTED|rate[_\s-]?limit[_\s-]?exceeded|quota[_\s-]?exceeded",
    re.IGNORECASE,
)
_TOOL_RESULT_TYPES = frozenset({"TOOL_RESULT", "GENERIC", "SYSTEM_MESSAGE"})
_SCAN_BYTES = 65536
_MAX_TAIL_BYTES = 512 * 1024


def _strip_effort_suffix(model_str: str) -> tuple[str, str | None]:
    norm = model_str.strip().lower().replace("_", "-")
    for level in ("xhigh", "high", "medium", "low"):
        suffix = f"-{level}"
        if norm.endswith(suffix) and len(norm) > len(suffix):
            return norm[: -len(suffix)], level
    return norm, None


def resolve_invoke_subagent_model(raw_entry: str) -> str | None:
    cleaned = (raw_entry or "").strip()
    if not cleaned:
        return None
    if cleaned in _UNIVERSAL_TIERS or _EXPLICIT_MODEL_RE.fullmatch(cleaned):
        return cleaned
    base_token, thought_level = _strip_effort_suffix(cleaned)
    base_model = _CANONICAL_BASE_MODELS.get(base_token)
    if base_model == "gemini-4-helium":
        return f"Gemini Helium ({_EFFORT_DISPLAY_LABELS.get(thought_level or 'medium', 'Medium')})"
    if base_model in ("gemini-4-neon", "gemini-4-carbon", "gemini-3.1-pro") or base_token.startswith(
        ("claude-opus", "claude-sonnet", "claude-3")
    ):
        return "pro"
    if base_model in ("gemini-4-hydrogen", "gemini-3.8-flash", "deepseek-v4.1-flash"):
        return "flash"
    if base_model == "gemini-3.1-flash-lite":
        return "flash_lite"
    if base_model in ("inherit", "gemini-4-argon"):
        return "inherit"
    return None


def resolve_role_key(role: str) -> str | None:
    if not role:
        return None
    for include_re, exclude_re, role_key in ROLE_ROUTING_TABLE:
        if include_re.search(role) and (exclude_re is None or not exclude_re.search(role)):
            return role_key
    return None


def _extract_cwds(payload: dict) -> list[str]:
    cwds: list[str] = []
    for key in ("cwd", "workspacePath", "workspace_path"):
        val = payload.get(key)
        if isinstance(val, str) and val.strip():
            cwds.append(val.strip())
    for key in ("workspacePaths", "workspace_paths"):
        vals = payload.get(key)
        if isinstance(vals, list):
            for item in vals:
                if isinstance(item, str) and item.strip():
                    cwds.append(item.strip())
    return cwds


def find_models_config(cwds: list[str]) -> Path | None:
    explicit = os.environ.get("AGYSTACK_MODELS_PATH", "").strip()
    if explicit:
        p = Path(explicit).expanduser()
        return p if p.is_file() else None

    candidates: list[Path] = []
    for cwd in cwds:
        candidates.append(Path(cwd) / ".agents" / "plugins" / "agystack" / "agystack-models.md")
    for env_key in ("AGYSTACK_PLUGIN_DIR", "PLUGIN_ROOT"):
        env_val = os.environ.get(env_key, "").strip()
        if env_val:
            candidates.append(Path(env_val).expanduser() / "agystack-models.md")
    candidates.append(Path.home() / ".gemini" / "config" / "plugins" / "agystack" / "agystack-models.md")
    candidates.append(Path(__file__).resolve().parents[4] / "agystack-models.md")

    for candidate in candidates:
        try:
            if candidate.is_file():
                return candidate
        except OSError:
            continue
    return None


def load_role_model(config_path: Path, role_key: str) -> str | None:
    target_key = role_key.strip().lower()
    content = config_path.read_text(encoding="utf-8", errors="replace")
    for line in content.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or ":" not in stripped:
            continue
        role_part, model_part = stripped.split(":", 1)
        role_aliases = [r.strip().lower() for r in role_part.split(",") if r.strip()]
        if role_part.strip().lower() == target_key or target_key in role_aliases:
            first_entry = model_part.split(",", 1)[0].strip()
            return resolve_invoke_subagent_model(first_entry)
    return None


def _field_text(val: object) -> str:
    if val is None:
        return ""
    if isinstance(val, str):
        return val
    return json.dumps(val, ensure_ascii=False)


def _check_transcript_allows(transcript_path: Path) -> bool:
    """Return True if the hook should allow (skip deny) based on scope or recent 429."""
    with transcript_path.open("rb") as f:
        head_text = f.read(_SCAN_BYTES).decode("utf-8", errors="replace")
        if not _SESSION_SCOPE_RE.search(head_text):
            return True

        pos = f.seek(0, os.SEEK_END)
        min_pos = max(0, pos - _MAX_TAIL_BYTES)
        carry = b""
        seen_tool_results = 0

        while pos > min_pos:
            read_start = max(min_pos, pos - _SCAN_BYTES)
            f.seek(read_start)
            chunk = f.read(pos - read_start)
            buf = chunk + carry
            pos = read_start

            lines = buf.split(b"\n")
            if pos > min_pos:
                carry = lines[0]
                complete_lines = lines[1:]
            else:
                if pos > 0:
                    f.seek(pos - 1)
                    if f.read(1) != b"\n":
                        lines = lines[1:]
                carry = b""
                complete_lines = lines

            for raw_line in reversed(complete_lines):
                line = raw_line.decode("utf-8", errors="replace").strip()
                if not line:
                    continue
                try:
                    entry = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not isinstance(entry, dict):
                    continue
                if entry.get("type") not in _TOOL_RESULT_TYPES and not entry.get("error"):
                    continue
                text = f"{_field_text(entry.get('content'))} {_field_text(entry.get('error'))}"
                if _QUOTA_ERROR_RE.search(text):
                    return True
                seen_tool_results += 1
                if seen_tool_results >= 3:
                    return False
    return False


def _format_deny_reason(role_key: str, configured: str) -> str:
    for prefix, fallback in _EXTENDED_DISPLAY_FALLBACKS:
        if configured.startswith(prefix):
            return (
                f'agystack-models.md configures "{role_key}" as "{configured}". '
                f'Retry with Model="{configured}" (or {fallback} if unsupported in your build or on HTTP 429).'
            )
    return (
        f'agystack-models.md configures "{role_key}" as "{configured}". '
        f'Retry with Model="{configured}" (or "inherit" on HTTP 429).'
    )


def evaluate_subagent_model(payload: dict) -> dict:
    tool_call = payload.get("toolCall") or payload.get("tool_call") or {}
    if not isinstance(tool_call, dict) or tool_call.get("name") != "invoke_subagent":
        return {}

    args = tool_call.get("args") or {}
    if not isinstance(args, dict):
        return {}

    type_name = str(args.get("TypeName") or "").strip().lower()
    if type_name in ("browser", "poteto-agent", "teamwork") or type_name.startswith("teamwork_"):
        return {}

    model_lower = str(args.get("Model") or "").strip().lower()
    if model_lower not in ("", "flash") and "hydrogen" not in model_lower:
        return {}

    role_key = resolve_role_key(str(args.get("Role") or ""))
    if role_key is None:
        return {}

    config_path = find_models_config(_extract_cwds(payload))
    if config_path is None:
        return {}

    configured = load_role_model(config_path, role_key)
    if not configured:
        return {}

    configured_lower = configured.lower()
    if configured_lower == model_lower:
        return {}

    transcript_raw = (
        payload.get("transcriptPath")
        or payload.get("transcript_path")
        or args.get("transcriptPath")
        or args.get("transcript_path")
    )
    if isinstance(transcript_raw, str) and transcript_raw.strip():
        t_path = Path(transcript_raw.strip()).expanduser()
        if t_path.is_file() and _check_transcript_allows(t_path):
            return {}

    return {
        "decision": "deny",
        "reason": _format_deny_reason(role_key, configured),
    }


def main() -> None:
    try:
        raw_input = sys.stdin.buffer.read().decode("utf-8", errors="replace")
        if not raw_input.strip():
            sys.stdout.write("{}\n")
            sys.exit(0)
        payload = json.loads(raw_input)
        result = evaluate_subagent_model(payload) if isinstance(payload, dict) else {}
        sys.stdout.write(json.dumps(result) + "\n")
        sys.exit(0)
    except Exception:
        sys.stdout.write("{}\n")
        sys.exit(0)


if __name__ == "__main__":
    main()
