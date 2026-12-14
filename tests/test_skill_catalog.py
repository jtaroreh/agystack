import json
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def get_principle_skills():
    skills_dir = REPO_ROOT / "skills"
    return sorted(skills_dir.glob("principle-*/SKILL.md"))


def test_principle_count():
    skills = get_principle_skills()
    assert len(skills) == 24, f"Expected 24 principle skills, found {len(skills)}"


def test_principle_frontmatter():
    skills = get_principle_skills()
    for skill_file in skills:
        content = skill_file.read_text(encoding="utf-8")
        assert content.startswith("---"), f"{skill_file} missing frontmatter delimiter"

        parts = content.split("---", 2)
        assert len(parts) >= 3, f"{skill_file} invalid frontmatter structure"
        frontmatter = parts[1]

        name_match = re.search(r"^name:\s*(.+)$", frontmatter, re.MULTILINE)
        desc_match = re.search(r"^description:\s*(.+)$", frontmatter, re.MULTILINE)

        assert name_match, f"{skill_file} missing 'name:' in frontmatter"
        assert desc_match, f"{skill_file} missing 'description:' in frontmatter"

        dir_name = skill_file.parent.name
        principle_name = name_match.group(1).strip().strip("'\"")
        assert principle_name == dir_name, f"{skill_file} name '{principle_name}' does not match dir '{dir_name}'"


def test_poteto_mode_indexes_all_principles():
    poteto_mode = (REPO_ROOT / "skills" / "poteto-mode" / "SKILL.md").read_text(encoding="utf-8")
    for skill_file in get_principle_skills():
        principle_name = skill_file.parent.name
        assert principle_name in poteto_mode, f"poteto-mode SKILL.md missing reference to {principle_name}"


def test_readme_indexes_all_principles():
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    for skill_file in get_principle_skills():
        slug = skill_file.parent.name.replace("principle-", "")
        assert (f"./skills/{skill_file.parent.name}/SKILL.md" in readme or
                f"skills/{skill_file.parent.name}" in readme or
                slug in readme), f"README.md missing reference to {skill_file.parent.name}"


def test_guide_indexes_all_principles():
    guide_principles = (REPO_ROOT / "docs" / "guide" / "08-principles.md").read_text(encoding="utf-8")
    for skill_file in get_principle_skills():
        slug = skill_file.parent.name.replace("principle-", "")
        assert (skill_file.parent.name in guide_principles or
                f"skills/{skill_file.parent.name}" in guide_principles or
                slug in guide_principles), f"08-principles.md missing reference to {skill_file.parent.name}"


def test_all_skills_match_directory():
    skills_dir = REPO_ROOT / "skills"
    all_skills = sorted(skills_dir.glob("*/SKILL.md"))
    assert len(all_skills) > 0, "No skills found in skills/"
    for skill_file in all_skills:
        content = skill_file.read_text(encoding="utf-8")
        assert content.startswith("---"), f"{skill_file} missing frontmatter delimiter"

        parts = content.split("---", 2)
        assert len(parts) >= 3, f"{skill_file} invalid frontmatter structure"
        frontmatter = parts[1]

        name_match = re.search(r"^name:\s*(.+)$", frontmatter, re.MULTILINE)
        desc_match = re.search(r"^description:\s*(.+)$", frontmatter, re.MULTILINE)
        assert name_match, f"{skill_file} missing 'name:' in frontmatter"
        assert desc_match, f"{skill_file} missing 'description:' in frontmatter"

        dir_name = skill_file.parent.name
        skill_name = name_match.group(1).strip().strip("'\"")
        assert skill_name == dir_name, f"{skill_file} name '{skill_name}' does not match dir '{dir_name}'"


def test_cloud_swarm_skill_name():
    cloud_swarm_file = REPO_ROOT / "skills" / "cloud-swarm" / "SKILL.md"
    assert cloud_swarm_file.exists()
    content = cloud_swarm_file.read_text(encoding="utf-8")
    parts = content.split("---", 2)
    name_match = re.search(r"^name:\s*(.+)$", parts[1], re.MULTILINE)
    assert name_match and name_match.group(1).strip().strip("'\"") == "cloud-swarm"


def test_no_swarm_skill_collision():
    skills_dir = REPO_ROOT / "skills"
    assert not (skills_dir / "swarm").exists(), "skills/swarm must not exist (shadows Antigravity built-in swarm skill)"
    for skill_file in sorted(skills_dir.glob("*/SKILL.md")):
        content = skill_file.read_text(encoding="utf-8")
        parts = content.split("---", 2)
        assert len(parts) >= 3, f"{skill_file} invalid frontmatter structure"
        name_match = re.search(r"^name:\s*(.+)$", parts[1], re.MULTILINE)
        assert name_match, f"{skill_file} missing 'name:' in frontmatter"
        skill_name = name_match.group(1).strip().strip("'\"")
        assert skill_name != "swarm", f"{skill_file} declares 'name: swarm' and shadows Antigravity's built-in swarm skill"


def _extract_readme_details_section(summary: str) -> str:
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    match = re.search(rf"<summary>{re.escape(summary)}</summary>(.*?)</details>", readme, re.DOTALL)
    assert match is not None, f"README.md missing '<summary>{summary}</summary>' section"
    return match.group(1)


def test_readme_indexes_all_non_principle_skills():
    all_skills_section = _extract_readme_details_section("all skills")
    skills_dir = REPO_ROOT / "skills"
    non_principle_skills = [
        skill_file
        for skill_file in sorted(skills_dir.glob("*/SKILL.md"))
        if not skill_file.parent.name.startswith("principle-")
    ]
    assert non_principle_skills, "No non-principle skills found in skills/"

    missing = []
    for skill_file in non_principle_skills:
        slug = skill_file.parent.name
        row_pattern = rf"^\|\s*\[`/{re.escape(slug)}`\]\((?:\./)?skills/{re.escape(slug)}/SKILL\.md\)\s*\|"
        if not re.search(row_pattern, all_skills_section, re.MULTILINE):
            missing.append(slug)

    assert not missing, f"README.md 'all skills' table missing skills: {missing}"


def test_readme_has_no_ghost_skills():
    all_skills_section = _extract_readme_details_section("all skills")
    table_rows = [
        line
        for line in all_skills_section.splitlines()
        if line.startswith("|") and not line.startswith("| skill |") and not line.startswith("|---")
    ]
    assert table_rows, "README.md 'all skills' table has no skill rows"

    seen_slugs: set[str] = set()
    ghosts: list[str] = []
    broken_links: list[str] = []
    duplicates: list[str] = []

    for row in table_rows:
        cells = row.split("|")
        assert len(cells) >= 3, f"Malformed skill table row in README.md: {row!r}"
        first_cell = cells[1]
        slugs = re.findall(r"`/([a-z0-9-]+)`", first_cell)
        assert slugs, f"README.md skill row missing `/<slug>` entry: {row!r}"
        link_targets = re.findall(r"\((?:\./)?skills/([a-z0-9-]+)/SKILL\.md\)", first_cell)
        if not link_targets or link_targets != slugs:
            broken_links.append(f"{row.strip()} -> {link_targets}")
        for slug in slugs:
            if slug in seen_slugs:
                duplicates.append(slug)
            seen_slugs.add(slug)
            if not (REPO_ROOT / "skills" / slug / "SKILL.md").is_file():
                ghosts.append(slug)

    examples_section = _extract_readme_details_section("all the examples")
    example_slugs = re.findall(r"(?:^|\s)/([a-z0-9-]+)(?=\s|$)", examples_section, re.MULTILINE)
    ghost_examples = sorted({slug for slug in example_slugs if not (REPO_ROOT / "skills" / slug / "SKILL.md").is_file()})

    playbooks_section = _extract_readme_details_section("the 23 playbooks")
    readme_playbooks = set(re.findall(r"\(\./skills/poteto-mode/playbooks/([^)]+)\)", playbooks_section))
    disk_playbooks = {p.name for p in (REPO_ROOT / "skills" / "poteto-mode" / "playbooks").glob("*.md")}
    playbook_drift = sorted(readme_playbooks ^ disk_playbooks)

    assert not ghosts, f"README.md 'all skills' table lists non-existent skills: {ghosts}"
    assert not broken_links, f"README.md 'all skills' table has invalid links: {broken_links}"
    assert not duplicates, f"README.md 'all skills' table has duplicate skills: {duplicates}"
    assert not ghost_examples, f"README.md 'all the examples' references non-existent skills: {ghost_examples}"
    assert not playbook_drift, f"README.md 'the 23 playbooks' out of sync with disk: {playbook_drift}"


def _strip_code_spans(text: str) -> str:
    without_fences = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
    return re.sub(r"`[^`\n]*`", "", without_fences)


def test_relative_markdown_links_resolve():
    files_to_check = [
        REPO_ROOT / "README.md",
        *sorted((REPO_ROOT / "agents").glob("*.md")),
        REPO_ROOT / "skills" / "poteto-mode" / "worker-principles.md",
        REPO_ROOT / "skills" / "poteto-mode" / "references" / "antigravity-tools.md",
        *sorted((REPO_ROOT / "skills").glob("*/SKILL.md")),
        *sorted((REPO_ROOT / "docs" / "guide").glob("*.md")),
    ]
    link_re = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
    broken: list[str] = []

    for md_file in files_to_check:
        cleaned = _strip_code_spans(md_file.read_text(encoding="utf-8"))
        for match in link_re.finditer(cleaned):
            raw_target = match.group(1).strip()
            if (
                raw_target.startswith(("http://", "https://", "mailto:", "file://", "#", "/"))
                or "<" in raw_target
                or ">" in raw_target
            ):
                continue
            path_part = raw_target.split("#", 1)[0]
            if not path_part:
                continue
            resolved = (md_file.parent / path_part).resolve()
            if not resolved.exists():
                rel_src = md_file.relative_to(REPO_ROOT).as_posix()
                broken.append(f"{rel_src} -> {raw_target}")

    assert not broken, "Broken relative markdown links found:\n" + "\n".join(broken)


def test_pstack_0_15_48_ported_skills_have_disable_model_invocation():
    for slug in ("reframe", "ketchup-video"):
        skill_file = REPO_ROOT / "skills" / slug / "SKILL.md"
        assert skill_file.is_file(), f"Missing ported skill: {skill_file}"
        content = skill_file.read_text(encoding="utf-8")
        parts = content.split("---", 2)
        assert len(parts) >= 3, f"{skill_file} invalid frontmatter structure"
        frontmatter = parts[1]
        assert re.search(r"^disable-model-invocation:\s*true$", frontmatter, re.MULTILINE), (
            f"{skill_file} must set disable-model-invocation: true"
        )
    assert not (REPO_ROOT / "skills" / "make-bot-ui").exists(), (
        "Cursor-only make-bot-ui must not be bundled in agystack"
    )


def test_core_skills_auto_discoverable_and_boundaries_preserved():
    skills_dir = REPO_ROOT / "skills"
    auto_discoverable: list[str] = []
    for skill_file in sorted(skills_dir.glob("*/SKILL.md")):
        content = skill_file.read_text(encoding="utf-8")
        parts = content.split("---", 2)
        assert len(parts) >= 3, f"{skill_file} invalid frontmatter structure"
        frontmatter = parts[1]
        if not re.search(r"^disable-model-invocation:\s*true$", frontmatter, re.MULTILINE):
            auto_discoverable.append(skill_file.parent.name)

    for core_slug in ("how", "why", "architect", "interrogate", "blast-radius", "correct", "unslop"):
        assert core_slug in auto_discoverable, (
            f"skills/{core_slug}/SKILL.md must omit disable-model-invocation: true to remain auto-discoverable"
        )

    for gated_slug in ("ketchup", "setup-agystack", "cloud-swarm", "in-your-own-words"):
        gated_file = skills_dir / gated_slug / "SKILL.md"
        assert gated_file.is_file(), f"Missing gated skill: {gated_file}"
        gated_parts = gated_file.read_text(encoding="utf-8").split("---", 2)
        assert len(gated_parts) >= 3, f"{gated_file} invalid frontmatter structure"
        assert re.search(r"^disable-model-invocation:\s*true$", gated_parts[1], re.MULTILINE), (
            f"skills/{gated_slug}/SKILL.md must set disable-model-invocation: true"
        )
        assert gated_slug not in auto_discoverable, (
            f"skills/{gated_slug}/SKILL.md must not be auto-discoverable"
        )

    assert len(auto_discoverable) == 14, (
        f"Expected 14 auto-discoverable skills, found {len(auto_discoverable)}: {auto_discoverable}"
    )

    unslop_content = (skills_dir / "unslop" / "SKILL.md").read_text(encoding="utf-8")
    assert "## Scope boundary" in unslop_content, "skills/unslop/SKILL.md must preserve ## Scope boundary"

    orchestrate_path = skills_dir / "poteto-mode" / "playbooks" / "orchestrate.md"
    assert orchestrate_path.is_file(), "skills/poteto-mode/playbooks/orchestrate.md must exist"


def test_pstack_0_15_51_ported_skills_and_lean_statechart():
    no_prose_file = REPO_ROOT / "skills" / "no-prose" / "SKILL.md"
    assert no_prose_file.is_file(), f"Missing ported skill: {no_prose_file}"
    no_prose_content = no_prose_file.read_text(encoding="utf-8")
    parts = no_prose_content.split("---", 2)
    assert len(parts) >= 3, f"{no_prose_file} invalid frontmatter structure"
    assert re.search(r"^disable-model-invocation:\s*true$", parts[1], re.MULTILINE), (
        f"{no_prose_file} must set disable-model-invocation: true"
    )
    assert re.search(r"\[[^\]]+\]\(\.\./poteto-mode/playbooks/eval\.md\)", no_prose_content), (
        f"{no_prose_file} must link ../poteto-mode/playbooks/eval.md"
    )

    for rel_path in (
        "skills/agystack-help/SKILL.md",
        "skills/agystack-help/references/recipes.md",
        "docs/guide/09-make-it-yours.md",
    ):
        doc_path = REPO_ROOT / rel_path
        assert doc_path.is_file(), f"Missing doc file: {rel_path}"
        assert "/no-prose" in doc_path.read_text(encoding="utf-8"), (
            f"{rel_path} must reference /no-prose"
        )

    for rel_path in (
        "skills/statechart/scripts/lean/Extract.lean",
        "skills/statechart/scripts/lean/pipeline.ts",
        "skills/statechart/scripts/test/lean-corpus/Clean/facts.json",
    ):
        assert (REPO_ROOT / rel_path).is_file(), f"Missing Lean statechart artifact: {rel_path}"

    pkg_path = REPO_ROOT / "skills" / "statechart" / "scripts" / "package.json"
    assert pkg_path.is_file(), f"Missing package manifest: {pkg_path}"
    pkg = json.loads(pkg_path.read_text(encoding="utf-8"))
    assert pkg.get("name") == "@agystack/statechart", (
        f"{pkg_path} must preserve name '@agystack/statechart', got {pkg.get('name')!r}"
    )


def test_worker_principles_bootstrap_and_size():
    worker_principles_path = REPO_ROOT / "skills" / "poteto-mode" / "worker-principles.md"
    assert worker_principles_path.is_file(), f"Missing worker principles file: {worker_principles_path}"
    raw_bytes = worker_principles_path.read_bytes()
    assert len(raw_bytes) < 7000, (
        f"skills/poteto-mode/worker-principles.md must be < 7000 bytes, got {len(raw_bytes)}"
    )
    content = raw_bytes.decode("utf-8")
    for skill_file in get_principle_skills():
        principle_name = skill_file.parent.name
        assert principle_name in content, f"worker-principles.md missing reference to {principle_name}"

    poteto_agent = (REPO_ROOT / "agents" / "poteto-agent.md").read_text(encoding="utf-8")
    assert "skills/poteto-mode/worker.md" in poteto_agent
    assert "skills/poteto-mode/worker-principles.md" in poteto_agent
    assert "poteto-mode SKILL.md in full" not in poteto_agent
    assert not re.search(r"Read\b[^\n]*SKILL\.md[^\n]*in full", poteto_agent), (
        "agents/poteto-agent.md must not mandate reading SKILL.md in full up front"
    )


def test_agents_md_char_budget():
    agents_md = (REPO_ROOT / "rules" / "AGENTS.md").read_text(encoding="utf-8")
    assert len(agents_md) <= 3800, (
        f"rules/AGENTS.md exceeded 3800 char budget: got {len(agents_md)} chars"
    )
