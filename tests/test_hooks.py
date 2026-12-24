import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOK_SCRIPT = (
    REPO_ROOT / "skills" / "poteto-mode" / "scripts" / "hooks" / "post_tool_lint.py"
)
SAFETY_HOOK_SCRIPT = (
    REPO_ROOT / "skills" / "poteto-mode" / "scripts" / "hooks" / "pre_tool_safety.py"
)


def run_hook(stdin_data: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(HOOK_SCRIPT)],
        input=stdin_data,
        capture_output=True,
        text=True,
        check=False,
    )


def run_safety_hook(
    stdin_data: str, env: dict | None = None
) -> subprocess.CompletedProcess:
    run_env = os.environ.copy()
    run_env.pop("NON_INTERACTIVE", None)
    run_env.pop("CI", None)
    run_env.pop("CLOUD_RUN_TASK_INDEX", None)
    run_env.setdefault("GIT_BRANCH", "main")
    if env:
        run_env.update(env)
    return subprocess.run(
        [sys.executable, str(SAFETY_HOOK_SCRIPT)],
        input=stdin_data,
        capture_output=True,
        text=True,
        check=False,
        env=run_env,
    )


class TestPostToolLintHook(unittest.TestCase):
    def test_hook_script_exists(self):
        self.assertTrue(
            HOOK_SCRIPT.is_file(), f"Hook script does not exist at {HOOK_SCRIPT}"
        )

    def test_non_matching_tool(self):
        payload = {
            "toolCall": {
                "name": "view_file",
                "args": {
                    "AbsolutePath": str(REPO_ROOT / "README.md")
                },
            }
        }
        result = run_hook(json.dumps(payload))
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout.strip()), {})

    def test_invalid_json_on_stdin(self):
        result = run_hook("invalid json payload {{}}")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout.strip()), {})

    def test_empty_stdin(self):
        result = run_hook("")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout.strip()), {})

    def test_formatter_formats_unformatted_python(self):
        with tempfile.TemporaryDirectory(dir=REPO_ROOT) as tmp_dir:
            temp_py = Path(tmp_dir) / "sample.py"
            temp_py.write_text("x=1;y=2\n", encoding="utf-8")

            payload = {
                "toolCall": {
                    "name": "write_to_file",
                    "args": {
                        "TargetFile": str(temp_py),
                        "CodeContent": "x=1;y=2\n",
                    },
                }
            }
            result = run_hook(json.dumps(payload))
            self.assertEqual(result.returncode, 0)
            self.assertEqual(json.loads(result.stdout.strip()), {})

            if not shutil.which("ruff"):
                self.skipTest("ruff not installed")
            formatted_content = temp_py.read_text(encoding="utf-8")
            self.assertNotEqual(formatted_content, "x=1;y=2\n")
            self.assertIn("x = 1", formatted_content)
            self.assertIn("y = 2", formatted_content)

    def test_replace_file_content_never_formats(self):
        with tempfile.TemporaryDirectory(dir=REPO_ROOT) as tmp_dir:
            temp_py = Path(tmp_dir) / "sample_replace.py"
            temp_py.write_text("x=1;y=2\n", encoding="utf-8")

            payload = {
                "toolCall": {
                    "name": "replace_file_content",
                    "args": {
                        "TargetFile": str(temp_py),
                    },
                }
            }
            result = run_hook(json.dumps(payload))
            self.assertEqual(result.returncode, 0)
            self.assertEqual(json.loads(result.stdout.strip()), {})
            self.assertEqual(temp_py.read_text(encoding="utf-8"), "x=1;y=2\n")

    def test_outside_workspace_ignored(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_py = Path(tmp_dir) / "outside.py"
            temp_py.write_text("x=1;y=2\n", encoding="utf-8")

            payload = {
                "toolCall": {
                    "name": "write_to_file",
                    "args": {
                        "TargetFile": str(temp_py),
                    },
                }
            }
            result = run_hook(json.dumps(payload))
            self.assertEqual(result.returncode, 0)
            self.assertEqual(json.loads(result.stdout.strip()), {})
            self.assertEqual(temp_py.read_text(encoding="utf-8"), "x=1;y=2\n")

    def test_json_excluded_from_formatting(self):
        with tempfile.TemporaryDirectory(dir=REPO_ROOT) as tmp_dir:
            temp_json = Path(tmp_dir) / "config.json"
            raw = '{\n  // keep comment\n  "foo": "bar"\n}\n'
            temp_json.write_text(raw, encoding="utf-8")

            payload = {
                "toolCall": {
                    "name": "write_to_file",
                    "args": {
                        "TargetFile": str(temp_json),
                    },
                }
            }
            result = run_hook(json.dumps(payload))
            self.assertEqual(result.returncode, 0)
            self.assertEqual(json.loads(result.stdout.strip()), {})
            self.assertEqual(temp_json.read_text(encoding="utf-8"), raw)

    def test_argument_aliases(self):
        aliases = ["TargetFile", "target_file", "AbsolutePath", "FilePath", "path"]
        with tempfile.TemporaryDirectory(dir=REPO_ROOT) as tmp_dir:
            for idx, alias in enumerate(aliases):
                temp_py = Path(tmp_dir) / f"sample_{idx}.py"
                temp_py.write_text("a=10;b=20\n", encoding="utf-8")
                payload = {
                    "toolCall": {
                        "name": "write_to_file",
                        "args": {
                            alias: str(temp_py),
                        },
                    }
                }
                result = run_hook(json.dumps(payload))
                self.assertEqual(result.returncode, 0)
                if not shutil.which("ruff"):
                    self.skipTest("ruff not installed")
                self.assertIn("a = 10", temp_py.read_text(encoding="utf-8"))


class TestPreToolSafetyHook(unittest.TestCase):
    def test_safety_hook_script_exists(self):
        self.assertTrue(
            SAFETY_HOOK_SCRIPT.is_file(),
            f"Safety hook script does not exist at {SAFETY_HOOK_SCRIPT}",
        )

    def test_safety_hook_safe_commands(self):
        safe_commands = [
            "pytest",
            "git status",
            "git push --force-with-lease origin feat/branch",
            "git push origin feat/branch -f",
            "rm -rf /tmp/scratch",
            "ls -la",
            "echo 'hello world'",
            'grep -ri "drop database" migrations/',
            "pytest -k test_drop_database",
            'git log --grep="drop database"',
            'cat test.sql | grep "drop database"',
            'find . -name "*.sql" -exec grep "drop database" {} +',
        ]
        for cmd in safe_commands:
            with self.subTest(cmd=cmd):
                payload = {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"command": cmd},
                    }
                }
                result = run_safety_hook(json.dumps(payload))
                self.assertEqual(result.returncode, 0)
                self.assertEqual(json.loads(result.stdout.strip()), {})

    def test_safety_hook_feature_branch_force_push_allowed(self):
        commands = [
            "git push --force",
            "git push -f origin",
            "git push origin -f",
        ]
        for cmd in commands:
            with self.subTest(cmd=cmd):
                payload = {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"command": cmd},
                    }
                }
                result = run_safety_hook(
                    json.dumps(payload), env={"GIT_BRANCH": "feature/refactor"}
                )
                self.assertEqual(result.returncode, 0)
                self.assertEqual(json.loads(result.stdout.strip()), {})

    def test_safety_hook_destructive_commands_interactive(self):
        destructive_commands = [
            "rm -rf /",
            "rm -fr /",
            "rm -Rf /",
            "rm -rf /*",
            "rm -r -f /",
            "rm -f -r /",
            "rm --recursive --force /",
            "rm --no-preserve-root /",
            'rm -rf "/"',
            "rm -rf '/*'",
            "rm -rf /etc",
            "rm -rf /usr",
            "rm -rf /var",
            "rm -rf ~",
            "rm -rf $HOME",
            "git push --force origin main",
            "git push -f origin main",
            "git push origin main -f",
            "git push origin main --force",
            "git push --force",
            "git push -f origin",
            "git push origin -f",
            "git -C /tmp push -f origin main",
            "git -c user.name=bot push --force origin main",
            "git push origin --delete main",
            "git push origin --delete master",
            "git push origin :main",
            "git push origin :master",
            "git push origin :refs/heads/main",
            "git push origin +main",
            "git push +master",
            "git push origin +HEAD:main",
            "git push +refs/heads/main",
            'drop database "testdb"',
            "drop database `testdb`",
            "drop database testdb",
            "DROP DATABASE production",
            'psql -c "DROP DATABASE testdb"',
            'mysql -e "drop database testdb"',
            'echo "DROP DATABASE testdb" | psql',
            'bash -c "rm -rf /"',
            "sh -c 'git push --force origin main'",
            'zsh -c "rm -rf /etc"',
            'eval "rm -rf /"',
            "bash -c 'psql -c \"DROP DATABASE prod\"'",
        ]
        for cmd in destructive_commands:
            with self.subTest(cmd=cmd):
                payload = {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"command": cmd},
                    }
                }
                result = run_safety_hook(json.dumps(payload))
                self.assertEqual(result.returncode, 0)
                parsed = json.loads(result.stdout.strip())
                self.assertEqual(
                    parsed.get("decision"),
                    "force_ask",
                    f"Command failed to prompt: {cmd}",
                )
                self.assertIn("Destructive command detected", parsed.get("reason", ""))

    def test_safety_hook_headless_rejects_destructive(self):
        headless_envs = [
            {"NON_INTERACTIVE": "1"},
            {"CI": "true"},
            {"CI": "1"},
            {"CLOUD_RUN_TASK_INDEX": "0"},
        ]
        destructive_commands = [
            "rm -rf /",
            "rm -rf /etc",
            "git push origin main -f",
            "git push --force",
            'bash -c "rm -rf /"',
            'drop database "testdb"',
            'psql -c "DROP DATABASE prod"',
        ]
        for env in headless_envs:
            for cmd in destructive_commands:
                with self.subTest(env=env, cmd=cmd):
                    payload = {
                        "toolCall": {
                            "name": "run_command",
                            "args": {"command": cmd},
                        }
                    }
                    result = run_safety_hook(json.dumps(payload), env=env)
                    self.assertEqual(result.returncode, 0)
                    parsed = json.loads(result.stdout.strip())
                    self.assertEqual(
                        parsed.get("decision"),
                        "deny",
                        f"Failed rejection in {env} for {cmd}",
                    )
                    self.assertEqual(
                        parsed.get("reason"),
                        "Destructive command rejected in headless/automated environment.",
                    )

    def test_safety_hook_headless_allows_safe(self):
        safe_commands = [
            "git status",
            'grep -ri "drop database" .',
            "pytest -k test_drop_database",
        ]
        for cmd in safe_commands:
            payload = {
                "toolCall": {
                    "name": "run_command",
                    "args": {"command": cmd},
                }
            }
            result = run_safety_hook(json.dumps(payload), env={"CI": "true"})
            self.assertEqual(result.returncode, 0)
            self.assertEqual(json.loads(result.stdout.strip()), {})

    def test_safety_hook_non_matching_tools(self):
        for tool_name in ["write_to_file", "view_file", "find_by_name"]:
            with self.subTest(tool_name=tool_name):
                payload = {
                    "toolCall": {
                        "name": tool_name,
                        "args": {"command": "rm -rf /"},
                    }
                }
                result = run_safety_hook(json.dumps(payload))
                self.assertEqual(result.returncode, 0)
                self.assertEqual(json.loads(result.stdout.strip()), {})

    def test_safety_hook_invalid_json(self):
        result = run_safety_hook("invalid json payload {{}}")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout.strip()), {})
        self.assertIn("JSON decode", result.stderr)

    def test_safety_hook_empty_stdin(self):
        result = run_safety_hook("")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout.strip()), {})


DELEGATION_HOOK_SCRIPT = (
    REPO_ROOT / "skills" / "poteto-mode" / "scripts" / "hooks" / "pre_tool_delegation.py"
)


def run_delegation_hook(
    stdin_data: str, env: dict | None = None
) -> subprocess.CompletedProcess:
    run_env = os.environ.copy()
    run_env.pop("NON_INTERACTIVE", None)
    run_env.pop("CI", None)
    run_env.pop("CLOUD_RUN_TASK_INDEX", None)
    run_env.pop("SUBAGENT", None)
    run_env.pop("IS_SUBAGENT", None)
    run_env.pop("ANTIGRAVITY_SUBAGENT_ID", None)
    run_env.pop("HEADLESS_NO_SUBAGENTS", None)
    run_env.pop("ALLOW_SUBAGENTS", None)
    run_env.pop("USER_OVERRIDE", None)
    run_env.pop("DIRECT_EXECUTION", None)
    run_env.pop("NO_SUBAGENTS", None)
    if env:
        run_env.update(env)
    return subprocess.run(
        [sys.executable, str(DELEGATION_HOOK_SCRIPT)],
        input=stdin_data,
        capture_output=True,
        text=True,
        check=False,
        env=run_env,
    )


class TestPreToolDelegationHook(unittest.TestCase):
    def test_delegation_hook_script_exists(self):
        self.assertTrue(
            DELEGATION_HOOK_SCRIPT.is_file(),
            f"Delegation hook script does not exist at {DELEGATION_HOOK_SCRIPT}",
        )

    def test_markdown_files_allowed(self):
        large_markdown = "# Markdown Title\n" + "\n".join(
            f"- Item {i}" for i in range(60)
        )
        for ext in [".md", ".markdown"]:
            for tool in ["write_to_file", "replace_file_content"]:
                with self.subTest(ext=ext, tool=tool):
                    payload = {
                        "toolCall": {
                            "name": tool,
                            "args": {
                                "TargetFile": f"docs/spec{ext}",
                                "CodeContent": large_markdown,
                            },
                        }
                    }
                    result = run_delegation_hook(json.dumps(payload))
                    self.assertEqual(result.returncode, 0)
                    self.assertEqual(json.loads(result.stdout.strip()), {})

    def test_scratch_and_slices_files_allowed(self):
        large_code = "\n".join(f"x_{i} = {i}" for i in range(60))
        scratch_paths = [
            "scratch/test_script.py",
            ".slices/slice_1.py",
            "receipts/summary.txt",
        ]
        for path in scratch_paths:
            with self.subTest(path=path):
                payload = {
                    "toolCall": {
                        "name": "write_to_file",
                        "args": {
                            "TargetFile": path,
                            "CodeContent": large_code,
                        },
                    }
                }
                result = run_delegation_hook(json.dumps(payload))
                self.assertEqual(result.returncode, 0)
                self.assertEqual(json.loads(result.stdout.strip()), {})

    def test_scratch_path_isolation_no_false_positive(self):
        large_code = "\n".join(f"x_{i} = {i}" for i in range(60))
        payload = {
            "toolCall": {
                "name": "write_to_file",
                "args": {
                    "TargetFile": "/some/project_scratch/file.py",
                    "CodeContent": large_code,
                },
            }
        }
        result = run_delegation_hook(json.dumps(payload))
        self.assertEqual(result.returncode, 0)
        parsed = json.loads(result.stdout.strip())
        self.assertEqual(parsed.get("decision"), "force_ask")

    def test_permitted_special_files(self):
        large_content = "\n".join(f"line_{i}" for i in range(60))
        special_files = [".gitignore", "score.json", "results.tsv"]
        for f in special_files:
            with self.subTest(file=f):
                payload = {
                    "toolCall": {
                        "name": "write_to_file",
                        "args": {
                            "TargetFile": f,
                            "CodeContent": large_content,
                        },
                    }
                }
                result = run_delegation_hook(json.dumps(payload))
                self.assertEqual(result.returncode, 0)
                self.assertEqual(json.loads(result.stdout.strip()), {})

    def test_replace_file_content_large_target_content_flagged(self):
        with tempfile.TemporaryDirectory(dir=REPO_ROOT) as tmp_dir:
            existing_file = Path(tmp_dir) / "target_mod.py"
            existing_file.write_text("orig\n", encoding="utf-8")
            large_target_content = "\n".join(f"line_{i} = {i}" for i in range(60))
            payload = {
                "toolCall": {
                    "name": "replace_file_content",
                    "args": {
                        "TargetFile": str(existing_file),
                        "ReplacementContent": "single_line = 1\n",
                        "TargetContent": large_target_content,
                    },
                }
            }
            result = run_delegation_hook(json.dumps(payload))
            self.assertEqual(result.returncode, 0)
            parsed = json.loads(result.stdout.strip())
            self.assertEqual(parsed.get("decision"), "force_ask")

    def test_trivial_edits_allowed(self):
        with tempfile.TemporaryDirectory(dir=REPO_ROOT) as tmp_dir:
            existing_file = Path(tmp_dir) / "mod.py"
            existing_file.write_text("a = 1\nb = 2\nc = 3\n", encoding="utf-8")

            for lines_count in [1, 2, 3, 25, 50]:
                content = "\n".join(f"val_{i} = {i}" for i in range(lines_count))
                with self.subTest(lines_count=lines_count):
                    payload = {
                        "toolCall": {
                            "name": "replace_file_content",
                            "args": {
                                "TargetFile": str(existing_file),
                                "ReplacementContent": content,
                            },
                        }
                    }
                    result = run_delegation_hook(json.dumps(payload))
                    self.assertEqual(result.returncode, 0)
                    self.assertEqual(json.loads(result.stdout.strip()), {})

    def test_nontrivial_code_edits_interactive_force_ask(self):
        large_code = "\n".join(f"def func_{i}(): pass" for i in range(60))
        with tempfile.TemporaryDirectory(dir=REPO_ROOT) as tmp_dir:
            existing_file = Path(tmp_dir) / "existing.py"
            existing_file.write_text("def base(): pass\n", encoding="utf-8")
            new_file = Path(tmp_dir) / "brand_new.py"

            payload_new = {
                "toolCall": {
                    "name": "write_to_file",
                    "args": {
                        "TargetFile": str(new_file),
                        "CodeContent": large_code,
                    },
                }
            }
            res_new = run_delegation_hook(json.dumps(payload_new))
            self.assertEqual(res_new.returncode, 0)
            parsed_new = json.loads(res_new.stdout.strip())
            self.assertEqual(parsed_new.get("decision"), "force_ask")
            self.assertIn(
                "Coordinator Code Delegation Invariant", parsed_new.get("reason", "")
            )

            payload_replace = {
                "toolCall": {
                    "name": "replace_file_content",
                    "args": {
                        "TargetFile": str(existing_file),
                        "ReplacementContent": large_code,
                    },
                }
            }
            res_rep = run_delegation_hook(json.dumps(payload_replace))
            self.assertEqual(res_rep.returncode, 0)
            parsed_rep = json.loads(res_rep.stdout.strip())
            self.assertEqual(parsed_rep.get("decision"), "force_ask")
            self.assertIn(
                "Coordinator Code Delegation Invariant", parsed_rep.get("reason", "")
            )

    def test_nontrivial_code_edits_headless_reject(self):
        large_code = "\n".join(f"var_{i} = {i}" for i in range(60))
        headless_envs = [
            {"NON_INTERACTIVE": "1"},
            {"CI": "1"},
            {"CI": "true"},
        ]
        with tempfile.TemporaryDirectory(dir=REPO_ROOT) as tmp_dir:
            target_py = Path(tmp_dir) / "feature.py"
            payload = {
                "toolCall": {
                    "name": "write_to_file",
                    "args": {
                        "TargetFile": str(target_py),
                        "CodeContent": large_code,
                    },
                }
            }
            for env in headless_envs:
                with self.subTest(env=env):
                    result = run_delegation_hook(json.dumps(payload), env=env)
                    self.assertEqual(result.returncode, 0)
                    parsed = json.loads(result.stdout.strip())
                    self.assertEqual(parsed.get("decision"), "reject")
                    self.assertIn(
                        "Coordinator Code Delegation Invariant",
                        parsed.get("reason", ""),
                    )

    def test_forty_five_line_helper_replacement_allowed(self):
        with tempfile.TemporaryDirectory(dir=REPO_ROOT) as tmp_dir:
            existing_file = Path(tmp_dir) / "helper.py"
            existing_file.write_text("def helper():\n    pass\n", encoding="utf-8")
            helper_replacement = "\n".join(f"    line_{i} = {i}" for i in range(45))
            payload = {
                "toolCall": {
                    "name": "replace_file_content",
                    "args": {
                        "TargetFile": str(existing_file),
                        "ReplacementContent": f"def helper():\n{helper_replacement}\n",
                    },
                }
            }
            result = run_delegation_hook(json.dumps(payload))
            self.assertEqual(result.returncode, 0)
            self.assertEqual(json.loads(result.stdout.strip()), {})

    def test_small_new_source_file_allowed(self):
        small_code = "\n".join(f"var_{i} = {i}" for i in range(30))
        with tempfile.TemporaryDirectory(dir=REPO_ROOT) as tmp_dir:
            target_py = Path(tmp_dir) / "new_small_file.py"
            payload = {
                "toolCall": {
                    "name": "write_to_file",
                    "args": {
                        "TargetFile": str(target_py),
                        "CodeContent": small_code,
                    },
                }
            }
            result = run_delegation_hook(json.dumps(payload))
            self.assertEqual(result.returncode, 0)
            self.assertEqual(json.loads(result.stdout.strip()), {})

    def test_large_new_source_file_delegation_required(self):
        large_code = "\n".join(f"var_{i} = {i}" for i in range(60))
        with tempfile.TemporaryDirectory(dir=REPO_ROOT) as tmp_dir:
            target_py = Path(tmp_dir) / "new_large_file.py"
            payload = {
                "toolCall": {
                    "name": "write_to_file",
                    "args": {
                        "TargetFile": str(target_py),
                        "CodeContent": large_code,
                    },
                }
            }
            result = run_delegation_hook(json.dumps(payload))
            self.assertEqual(result.returncode, 0)
            parsed = json.loads(result.stdout.strip())
            self.assertEqual(parsed.get("decision"), "force_ask")
            self.assertIn(
                "Coordinator Code Delegation Invariant", parsed.get("reason", "")
            )

    def test_user_override_transcript_bypass(self):
        large_code = "\n".join(f"var_{i} = {i}" for i in range(60))
        override_phrases = [
            "Please do this directly without creating a subagent.",
            "no subagents for this task",
            "execute directly please",
            "edit directly",
            "write directly to the file",
            "direct execution mode",
            "user override: implement the fix",
        ]
        for phrase in override_phrases:
            with self.subTest(phrase=phrase):
                with tempfile.TemporaryDirectory(dir=REPO_ROOT) as tmp_dir:
                    target_py = Path(tmp_dir) / "override_target.py"
                    transcript_file = Path(tmp_dir) / "transcript.jsonl"
                    user_msg = {
                        "step_index": 1,
                        "type": "USER_INPUT",
                        "content": phrase,
                    }
                    transcript_file.write_text(
                        json.dumps(user_msg) + "\n", encoding="utf-8"
                    )

                    payload = {
                        "toolCall": {
                            "name": "write_to_file",
                            "args": {
                                "TargetFile": str(target_py),
                                "CodeContent": large_code,
                            },
                        },
                        "transcriptPath": str(transcript_file),
                    }
                    result = run_delegation_hook(json.dumps(payload))
                    self.assertEqual(result.returncode, 0)
                    self.assertEqual(json.loads(result.stdout.strip()), {})

    def test_user_override_env_bypass(self):
        large_code = "\n".join(f"var_{i} = {i}" for i in range(60))
        override_envs = [
            {"USER_OVERRIDE": "1"},
            {"USER_OVERRIDE": "true"},
            {"DIRECT_EXECUTION": "1"},
            {"DIRECT_EXECUTION": "yes"},
            {"NO_SUBAGENTS": "1"},
            {"NO_SUBAGENTS": "on"},
        ]
        with tempfile.TemporaryDirectory(dir=REPO_ROOT) as tmp_dir:
            target_py = Path(tmp_dir) / "override_env_target.py"
            payload = {
                "toolCall": {
                    "name": "write_to_file",
                    "args": {
                        "TargetFile": str(target_py),
                        "CodeContent": large_code,
                    },
                }
            }
            for env in override_envs:
                with self.subTest(env=env):
                    result = run_delegation_hook(json.dumps(payload), env=env)
                    self.assertEqual(result.returncode, 0)
                    self.assertEqual(json.loads(result.stdout.strip()), {})

    def test_cloud_run_task_permits_writes(self):
        large_code = "\n".join(f"var_{i} = {i}" for i in range(60))
        with tempfile.TemporaryDirectory(dir=REPO_ROOT) as tmp_dir:
            target_py = Path(tmp_dir) / "cloud_task_file.py"
            payload = {
                "toolCall": {
                    "name": "write_to_file",
                    "args": {
                        "TargetFile": str(target_py),
                        "CodeContent": large_code,
                    },
                }
            }
            result = run_delegation_hook(
                json.dumps(payload), env={"CLOUD_RUN_TASK_INDEX": "0"}
            )
            self.assertEqual(result.returncode, 0)
            self.assertEqual(json.loads(result.stdout.strip()), {})

    def test_coordinator_prompt_does_not_bypass(self):
        large_code = "\n".join(f"var_{i} = {i}" for i in range(60))
        with tempfile.TemporaryDirectory(dir=REPO_ROOT) as tmp_dir:
            target_py = Path(tmp_dir) / "feature_code.py"
            transcript_file = Path(tmp_dir) / "coordinator_transcript.jsonl"
            first_msg = {
                "step_index": 0,
                "content": "You are an engineer tasked with implementing the feature.\nYour task is to refactor the auth system.",
            }
            transcript_file.write_text(json.dumps(first_msg) + "\n", encoding="utf-8")

            payload = {
                "toolCall": {
                    "name": "write_to_file",
                    "args": {
                        "TargetFile": str(target_py),
                        "CodeContent": large_code,
                    },
                },
                "transcriptPath": str(transcript_file),
            }
            result = run_delegation_hook(json.dumps(payload))
            self.assertEqual(result.returncode, 0)
            parsed = json.loads(result.stdout.strip())
            self.assertEqual(parsed.get("decision"), "force_ask")

    def test_subagent_env_bypass(self):
        large_code = "\n".join(f"var_{i} = {i}" for i in range(60))
        subagent_envs = [
            {"SUBAGENT": "1"},
            {"IS_SUBAGENT": "1"},
            {"ANTIGRAVITY_SUBAGENT_ID": "agent-xyz-987"},
        ]
        with tempfile.TemporaryDirectory(dir=REPO_ROOT) as tmp_dir:
            target_py = Path(tmp_dir) / "subagent_work.py"
            payload = {
                "toolCall": {
                    "name": "write_to_file",
                    "args": {
                        "TargetFile": str(target_py),
                        "CodeContent": large_code,
                    },
                }
            }
            for env in subagent_envs:
                with self.subTest(env=env):
                    result = run_delegation_hook(json.dumps(payload), env=env)
                    self.assertEqual(result.returncode, 0)
                    self.assertEqual(json.loads(result.stdout.strip()), {})

    def test_subagent_transcript_bypass(self):
        large_code = "\n".join(f"var_{i} = {i}" for i in range(60))
        with tempfile.TemporaryDirectory(dir=REPO_ROOT) as tmp_dir:
            target_py = Path(tmp_dir) / "subagent_file.py"
            transcript_file = Path(tmp_dir) / "transcript.jsonl"
            first_msg = {
                "step_index": 0,
                "content": "poteto-agent, surgical code implementation delegate.\nTask is to write code.",
            }
            transcript_file.write_text(json.dumps(first_msg) + "\n", encoding="utf-8")

            payload = {
                "toolCall": {
                    "name": "write_to_file",
                    "args": {
                        "TargetFile": str(target_py),
                        "CodeContent": large_code,
                    },
                },
                "transcriptPath": str(transcript_file),
            }
            result = run_delegation_hook(json.dumps(payload))
            self.assertEqual(result.returncode, 0)
            self.assertEqual(json.loads(result.stdout.strip()), {})

    def test_headless_bypass_when_subagents_disabled(self):
        large_code = "\n".join(f"var_{i} = {i}" for i in range(60))
        bypass_envs = [
            {"NON_INTERACTIVE": "1", "HEADLESS_NO_SUBAGENTS": "1"},
            {"CI": "true", "ALLOW_SUBAGENTS": "0"},
            {"NON_INTERACTIVE": "1", "ALLOW_SUBAGENTS": "false"},
        ]
        with tempfile.TemporaryDirectory(dir=REPO_ROOT) as tmp_dir:
            target_py = Path(tmp_dir) / "headless_code.py"
            payload = {
                "toolCall": {
                    "name": "write_to_file",
                    "args": {
                        "TargetFile": str(target_py),
                        "CodeContent": large_code,
                    },
                }
            }
            for env in bypass_envs:
                with self.subTest(env=env):
                    result = run_delegation_hook(json.dumps(payload), env=env)
                    self.assertEqual(result.returncode, 0)
                    self.assertEqual(json.loads(result.stdout.strip()), {})

    def test_empty_and_invalid_json(self):
        for invalid_input in ["", "   \n", "invalid json {{}}", '{"unclosed": ']:
            with self.subTest(invalid_input=invalid_input):
                result = run_delegation_hook(invalid_input)
                self.assertEqual(result.returncode, 0)
                self.assertEqual(json.loads(result.stdout.strip()), {})

    def test_non_matching_tool(self):
        payload = {
            "toolCall": {
                "name": "run_command",
                "args": {"command": "echo test"},
            }
        }
        result = run_delegation_hook(json.dumps(payload))
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout.strip()), {})

    def test_argument_aliases(self):
        aliases = ["TargetFile", "target_file", "AbsolutePath", "FilePath", "path"]
        for alias in aliases:
            with self.subTest(alias=alias):
                payload = {
                    "toolCall": {
                        "name": "write_to_file",
                        "args": {
                            alias: "scratch/test.py",
                            "CodeContent": "print('hello')",
                        },
                    }
                }
                result = run_delegation_hook(json.dumps(payload))
                self.assertEqual(result.returncode, 0)
                self.assertEqual(json.loads(result.stdout.strip()), {})

    def test_view_file_rules_does_not_trigger_user_override(self):
        large_code = "\n".join(f"var_{i} = {i}" for i in range(60))
        with tempfile.TemporaryDirectory(dir=REPO_ROOT) as tmp_dir:
            target_py = Path(tmp_dir) / "auth_service.py"
            transcript_file = Path(tmp_dir) / "transcript.jsonl"
            steps = [
                {
                    "step_index": 0,
                    "type": "USER_INPUT",
                    "source": "USER",
                    "content": "Please refactor the authentication system.",
                },
                {
                    "step_index": 1,
                    "type": "GENERIC",
                    "source": "MODEL",
                    "content": "Tool output from view_file AGENTS.md: do this directly and no subagents for trivial edits.",
                },
                {
                    "step_index": 2,
                    "type": "PLANNER_RESPONSE",
                    "source": "SYSTEM",
                    "content": "Read rules/AGENTS.md: do this directly without subagents.",
                },
            ]
            transcript_file.write_text(
                "\n".join(json.dumps(s) for s in steps) + "\n", encoding="utf-8"
            )

            payload = {
                "toolCall": {
                    "name": "write_to_file",
                    "args": {
                        "TargetFile": str(target_py),
                        "CodeContent": large_code,
                    },
                },
                "transcriptPath": str(transcript_file),
            }
            result = run_delegation_hook(json.dumps(payload))
            self.assertEqual(result.returncode, 0)
            parsed = json.loads(result.stdout.strip())
            self.assertEqual(parsed.get("decision"), "force_ask")
            self.assertIn(
                "Coordinator Code Delegation Invariant", parsed.get("reason", "")
            )

    def test_coordinator_reading_skill_does_not_become_subagent(self):
        large_code = "\n".join(f"var_{i} = {i}" for i in range(60))
        with tempfile.TemporaryDirectory(dir=REPO_ROOT) as tmp_dir:
            target_py = Path(tmp_dir) / "auth_service.py"
            transcript_file = Path(tmp_dir) / "transcript.jsonl"
            steps = [
                {
                    "step_index": 0,
                    "type": "USER_INPUT",
                    "source": "USER",
                    "content": "You are a coordinator tasked with implementing the feature.\nRefactor the auth system.",
                },
                {
                    "step_index": 1,
                    "type": "GENERIC",
                    "source": "MODEL",
                    "content": "Tool output from view_file SKILL.md: poteto-agent subagent delegate protocol.",
                },
                {
                    "step_index": 2,
                    "type": "GENERIC",
                    "source": "MODEL",
                    "content": "Reviewing SKILL.md: adversarial reviewer subagent.",
                },
            ]
            transcript_file.write_text(
                "\n".join(json.dumps(s) for s in steps) + "\n", encoding="utf-8"
            )

            payload = {
                "toolCall": {
                    "name": "write_to_file",
                    "args": {
                        "TargetFile": str(target_py),
                        "CodeContent": large_code,
                    },
                },
                "transcriptPath": str(transcript_file),
            }
            result = run_delegation_hook(json.dumps(payload))
            self.assertEqual(result.returncode, 0)
            parsed = json.loads(result.stdout.strip())
            self.assertEqual(parsed.get("decision"), "force_ask")
            self.assertIn(
                "Coordinator Code Delegation Invariant", parsed.get("reason", "")
            )


SUBAGENT_MODEL_HOOK_SCRIPT = (
    REPO_ROOT
    / "skills"
    / "poteto-mode"
    / "scripts"
    / "hooks"
    / "pre_tool_subagent_model.py"
)


def run_subagent_model_hook(
    stdin_data: str | bytes,
    env: dict | None = None,
    home_dir: Path | None = None,
) -> subprocess.CompletedProcess:
    run_env = os.environ.copy()
    for key in ("AGYSTACK_MODELS_PATH", "AGYSTACK_PLUGIN_DIR", "PLUGIN_ROOT"):
        run_env.pop(key, None)
    if home_dir is not None:
        run_env["HOME"] = str(home_dir)
    if env:
        run_env.update(env)
    if isinstance(stdin_data, bytes):
        return subprocess.run(
            [sys.executable, str(SUBAGENT_MODEL_HOOK_SCRIPT)],
            input=stdin_data,
            capture_output=True,
            check=False,
            env=run_env,
        )
    return subprocess.run(
        [sys.executable, str(SUBAGENT_MODEL_HOOK_SCRIPT)],
        input=stdin_data,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
        env=run_env,
    )


def _write_global_models(home_dir: Path, content: str) -> Path:
    cfg = home_dir / ".gemini" / "config" / "plugins" / "agystack" / "agystack-models.md"
    cfg.parent.mkdir(parents=True, exist_ok=True)
    cfg.write_text(content, encoding="utf-8")
    return cfg


def _invoke_payload(
    role: str,
    model: str = "flash",
    type_name: str = "research",
    transcript_path: str | None = None,
    workspace_paths: list[str] | None = None,
    snake_case: bool = False,
) -> dict:
    payload: dict = {
        "toolCall": {
            "name": "invoke_subagent",
            "args": {
                "TypeName": type_name,
                "Role": role,
                "Model": model,
                "Prompt": "Explore the module.",
            },
        }
    }
    if transcript_path is not None:
        key = "transcript_path" if snake_case else "transcriptPath"
        payload[key] = transcript_path
    if workspace_paths is not None:
        key = "workspace_paths" if snake_case else "workspacePaths"
        payload[key] = workspace_paths
    return payload


def _write_transcript(path: Path, entries: list[dict]) -> Path:
    path.write_text(
        "\n".join(json.dumps(e, ensure_ascii=False) for e in entries) + "\n",
        encoding="utf-8",
    )
    return path


class TestPreToolSubagentModelHook(unittest.TestCase):
    def test_hook_script_exists_and_is_executable(self):
        self.assertTrue(SUBAGENT_MODEL_HOOK_SCRIPT.is_file())
        self.assertTrue(os.access(SUBAGENT_MODEL_HOOK_SCRIPT, os.X_OK))

    def test_matching_roles_deny_on_flash_empty_and_hydrogen(self):
        roles = [
            ("Codebase Explorer", "how explorer"),
            ("Subsystem Explorer (API)", "how explorer"),
            ("Transcript Miner", "how explorer"),
            ("Git Investigator", "why investigators"),
        ]
        models = ["flash", "", "Gemini Hydrogen (High)"]
        with tempfile.TemporaryDirectory() as tmp_dir:
            home = Path(tmp_dir) / "home"
            _write_global_models(
                home,
                "how explorer: Gemini Helium (Medium)\nwhy investigators: pro\n",
            )
            transcript = _write_transcript(
                Path(tmp_dir) / "transcript.jsonl",
                [{"type": "USER_INPUT", "content": "Run /agystack how this works"}],
            )
            for role, role_key in roles:
                expected = "Gemini Helium (Medium)" if role_key == "how explorer" else "pro"
                for model in models:
                    with self.subTest(role=role, model=model):
                        res = run_subagent_model_hook(
                            json.dumps(
                                _invoke_payload(
                                    role=role,
                                    model=model,
                                    transcript_path=str(transcript),
                                )
                            ),
                            home_dir=home,
                        )
                        self.assertEqual(res.returncode, 0)
                        parsed = json.loads(res.stdout.strip())
                        self.assertEqual(parsed.get("decision"), "deny")
                        self.assertNotIn("overwrite", parsed)
                        self.assertEqual(
                            parsed.get("reason"),
                            f'agystack-models.md configures "{role_key}" as "{expected}". '
                            f'Retry with Model="{expected}" (or "inherit" on HTTP 429).',
                        )

    def test_excluded_and_unrecognized_roles_return_empty(self):
        cases = [
            ("Arena Cross-Judge", "research", "flash"),
            ("Security Audit Reviewer", "research", "flash"),
            ("Research Angle Reviewer", "research", "flash"),
            ("Adversarial Investigator", "research", "flash"),
            ("Research refactor", "poteto-agent", "flash"),
            ("Fix typo", "poteto-agent", "flash"),
            ("Codebase Explorer", "browser", "flash"),
            ("Quick Lookup", "research", "flash"),
        ]
        with tempfile.TemporaryDirectory() as tmp_dir:
            home = Path(tmp_dir) / "home"
            _write_global_models(
                home,
                "how explorer: pro\nwhy investigators: pro\n",
            )
            transcript = _write_transcript(
                Path(tmp_dir) / "transcript.jsonl",
                [{"type": "USER_INPUT", "content": "Run /how foo"}],
            )
            for role, type_name, model in cases:
                with self.subTest(role=role, type_name=type_name):
                    res = run_subagent_model_hook(
                        json.dumps(
                            _invoke_payload(
                                role=role,
                                model=model,
                                type_name=type_name,
                                transcript_path=str(transcript),
                            )
                        ),
                        home_dir=home,
                    )
                    self.assertEqual(res.returncode, 0)
                    self.assertEqual(json.loads(res.stdout.strip()), {})

    def test_allowed_tiers_and_matching_model_return_empty(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            home = Path(tmp_dir) / "home"
            _write_global_models(home, "how explorer: Gemini Helium (Medium)\n")
            transcript = _write_transcript(
                Path(tmp_dir) / "transcript.jsonl",
                [{"type": "USER_INPUT", "content": "/poteto-mode"}],
            )
            for model in ("inherit", "flash_lite", "pro", "Gemini Helium (Medium)"):
                with self.subTest(model=model):
                    res = run_subagent_model_hook(
                        json.dumps(
                            _invoke_payload(
                                role="Codebase Explorer",
                                model=model,
                                transcript_path=str(transcript),
                            )
                        ),
                        home_dir=home,
                    )
                    self.assertEqual(res.returncode, 0)
                    self.assertEqual(json.loads(res.stdout.strip()), {})

    def test_cwd_shadowing_rules(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            home = root / "home"
            _write_global_models(home, "how explorer: pro\n")
            cwd = root / "workspace"
            cwd.mkdir()
            (cwd / "agystack-models.md").write_text(
                "how explorer: flash\n", encoding="utf-8"
            )
            transcript = _write_transcript(
                root / "transcript.jsonl",
                [{"type": "USER_INPUT", "content": "/how auth"}],
            )

            res_bare = run_subagent_model_hook(
                json.dumps(
                    _invoke_payload(
                        role="Codebase Explorer",
                        model="flash",
                        transcript_path=str(transcript),
                        workspace_paths=[str(cwd)],
                    )
                ),
                home_dir=home,
            )
            self.assertEqual(res_bare.returncode, 0)
            parsed_bare = json.loads(res_bare.stdout.strip())
            self.assertEqual(parsed_bare.get("decision"), "deny")
            self.assertIn('"pro"', parsed_bare.get("reason", ""))

            ws_plugin_cfg = cwd / ".agents" / "plugins" / "agystack" / "agystack-models.md"
            ws_plugin_cfg.parent.mkdir(parents=True, exist_ok=True)
            ws_plugin_cfg.write_text(
                "how explorer: Gemini Helium (High)\n", encoding="utf-8"
            )
            res_ws = run_subagent_model_hook(
                json.dumps(
                    _invoke_payload(
                        role="Codebase Explorer",
                        model="flash",
                        transcript_path=str(transcript),
                        workspace_paths=[str(cwd)],
                    )
                ),
                home_dir=home,
            )
            self.assertEqual(res_ws.returncode, 0)
            parsed_ws = json.loads(res_ws.stdout.strip())
            self.assertEqual(parsed_ws.get("decision"), "deny")
            self.assertIn('"Gemini Helium (High)"', parsed_ws.get("reason", ""))

    def test_large_transcript_head_scope_and_unrelated_session(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            home = root / "home"
            _write_global_models(home, "how explorer: pro\n")
            filler = [{"type": "USER_INPUT", "content": "x" * 2048} for _ in range(70)]

            scoped_transcript = _write_transcript(
                root / "scoped.jsonl",
                [{"type": "USER_INPUT", "content": "Using /agystack workflow"}, *filler],
            )
            self.assertGreater(scoped_transcript.stat().st_size, 128 * 1024)
            res_scoped = run_subagent_model_hook(
                json.dumps(
                    _invoke_payload(
                        role="Codebase Explorer",
                        model="flash",
                        transcript_path=str(scoped_transcript),
                    )
                ),
                home_dir=home,
            )
            self.assertEqual(json.loads(res_scoped.stdout.strip()).get("decision"), "deny")

            unrelated_transcript = _write_transcript(
                root / "unrelated.jsonl",
                [{"type": "USER_INPUT", "content": "Unrelated chat"}, *filler],
            )
            res_unrelated = run_subagent_model_hook(
                json.dumps(
                    _invoke_payload(
                        role="Codebase Explorer",
                        model="flash",
                        transcript_path=str(unrelated_transcript),
                    )
                ),
                home_dir=home,
            )
            self.assertEqual(json.loads(res_unrelated.stdout.strip()), {})

    def test_recent_429_bypass_and_false_positive_rejection(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            home = root / "home"
            _write_global_models(home, "how explorer: pro\n")
            head = [{"type": "USER_INPUT", "content": "/agystack run"}]

            for idx, err_text in enumerate(
                ("HTTP 429 Too Many Requests", "RESOURCE_EXHAUSTED quota", '{"status": 429}')
            ):
                with self.subTest(err_text=err_text):
                    t_path = _write_transcript(
                        root / f"quota_{idx}.jsonl",
                        [
                            *head,
                            {"type": "TOOL_RESULT", "content": err_text},
                        ],
                    )
                    res = run_subagent_model_hook(
                        json.dumps(
                            _invoke_payload(
                                role="Codebase Explorer",
                                model="flash",
                                transcript_path=str(t_path),
                            )
                        ),
                        home_dir=home,
                    )
                    self.assertEqual(json.loads(res.stdout.strip()), {})

            bare_429_transcript = _write_transcript(
                root / "bare_429.jsonl",
                [
                    *head,
                    {"type": "TOOL_RESULT", "content": "Check line 429 and PR #429"},
                    {"type": "USER_INPUT", "content": "We saw HTTP 429 earlier"},
                ],
            )
            res_bare = run_subagent_model_hook(
                json.dumps(
                    _invoke_payload(
                        role="Codebase Explorer",
                        model="flash",
                        transcript_path=str(bare_429_transcript),
                    )
                ),
                home_dir=home,
            )
            self.assertEqual(json.loads(res_bare.stdout.strip()).get("decision"), "deny")

            stale_429_transcript = _write_transcript(
                root / "stale_429.jsonl",
                [
                    *head,
                    {"type": "TOOL_RESULT", "content": "HTTP 429 earlier"},
                    {"type": "TOOL_RESULT", "content": "ok 1"},
                    {"type": "GENERIC", "content": "ok 2"},
                    {"type": "SYSTEM_MESSAGE", "content": "ok 3"},
                ],
            )
            res_stale = run_subagent_model_hook(
                json.dumps(
                    _invoke_payload(
                        role="Codebase Explorer",
                        model="flash",
                        transcript_path=str(stale_429_transcript),
                    )
                ),
                home_dir=home,
            )
            self.assertEqual(json.loads(res_stale.stdout.strip()).get("decision"), "deny")

    def test_model_normalization_edge_cases(self):
        cases = [
            ("gemini-4-helium-medium", "flash", "deny", "Gemini Helium (Medium)"),
            ("gemini-4-neon-high", "flash", "deny", "pro"),
            ("Gemini Neon (High)", "flash", "deny", "Gemini Neon (High)"),
            ("Gemini Carbon (High)", "flash", "deny", "Gemini Carbon (High)"),
            ("Orchestrator (Neon)", "flash", "deny", "Orchestrator (Neon)"),
            ("gemini-4-hydrogen-high", "", "deny", "flash"),
        ]
        fallback_checks = {
            "Gemini Neon (High)": ('"pro" or "inherit"', "pro"),
            "Gemini Carbon (High)": ('"pro" or "inherit"', "pro"),
            "Orchestrator (Neon)": ('"inherit"', "inherit"),
        }
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            home = root / "home"
            transcript = _write_transcript(
                root / "transcript.jsonl",
                [{"type": "USER_INPUT", "content": "/agystack"}],
            )
            for idx, (configured, called_model, expected_decision, expected_model) in enumerate(cases):
                with self.subTest(configured=configured, called_model=called_model):
                    cfg = root / f"models_{idx}.md"
                    cfg.write_text(f"how explorer: {configured}\n", encoding="utf-8")
                    res = run_subagent_model_hook(
                        json.dumps(
                            _invoke_payload(
                                role="Codebase Explorer",
                                model=called_model,
                                transcript_path=str(transcript),
                            )
                        ),
                        env={"AGYSTACK_MODELS_PATH": str(cfg)},
                        home_dir=home,
                    )
                    self.assertEqual(res.returncode, 0)
                    parsed = json.loads(res.stdout.strip())
                    self.assertEqual(parsed.get("decision"), expected_decision)
                    reason = parsed.get("reason", "")
                    if expected_model is not None:
                        self.assertIn(f'Model="{expected_model}"', reason)
                    if configured in fallback_checks:
                        hint, retry_model = fallback_checks[configured]
                        self.assertIn(hint, reason)
                        self.assertIn("if unsupported in your build", reason)
                        retry_res = run_subagent_model_hook(
                            json.dumps(
                                _invoke_payload(
                                    role="Codebase Explorer",
                                    model=retry_model,
                                    transcript_path=str(transcript),
                                )
                            ),
                            env={"AGYSTACK_MODELS_PATH": str(cfg)},
                            home_dir=home,
                        )
                        self.assertEqual(retry_res.returncode, 0)
                        self.assertEqual(json.loads(retry_res.stdout.strip()), {})

    def test_default_flash_ignores_missing_transcript(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            home = Path(tmp_dir) / "home"
            _write_global_models(home, "how explorer: flash\n")
            res = run_subagent_model_hook(
                json.dumps(
                    _invoke_payload(
                        role="Codebase Explorer",
                        model="flash",
                        transcript_path=str(Path(tmp_dir) / "missing_transcript.jsonl"),
                    )
                ),
                home_dir=home,
            )
            self.assertEqual(res.returncode, 0)
            self.assertEqual(json.loads(res.stdout.strip()), {})

    def test_non_ascii_utf8_and_snake_case_payload_keys(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            home = root / "home"
            _write_global_models(home, "how explorer: flash\n")
            ws = root / "ワークスペース_Jörg"
            ws_cfg = ws / ".agents" / "plugins" / "agystack" / "agystack-models.md"
            ws_cfg.parent.mkdir(parents=True, exist_ok=True)
            ws_cfg.write_text("how explorer: pro\n", encoding="utf-8")
            transcript = _write_transcript(
                ws / "тpанскрипт.jsonl",
                [{"type": "USER_INPUT", "content": "Run /how subsystem"}],
            )
            payload_bytes = json.dumps(
                _invoke_payload(
                    role="Codebase Explorer",
                    model="flash",
                    transcript_path=str(transcript),
                    workspace_paths=[str(ws)],
                    snake_case=True,
                ),
                ensure_ascii=False,
            ).encode("utf-8")
            res = run_subagent_model_hook(payload_bytes, home_dir=home)
            self.assertEqual(res.returncode, 0)
            parsed = json.loads(res.stdout.decode("utf-8").strip())
            self.assertEqual(parsed.get("decision"), "deny")
            self.assertIn('Model="pro"', parsed.get("reason", ""))

    def test_empty_and_invalid_json_return_empty(self):
        for raw in ("", "   \n", "not json {{", '{"unclosed": '):
            with self.subTest(raw=raw):
                res = run_subagent_model_hook(raw)
                self.assertEqual(res.returncode, 0)
                self.assertEqual(json.loads(res.stdout.strip()), {})

    def test_large_tail_entries_preserve_recent_429_bypass(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            home = root / "home"
            _write_global_models(home, "how explorer: pro\n")
            head = [{"type": "USER_INPUT", "content": "/agystack run"}]
            huge = "x" * (80 * 1024)

            t_planner = _write_transcript(
                root / "large_planner.jsonl",
                [
                    *head,
                    {"type": "TOOL_RESULT", "content": "HTTP 429 Too Many Requests"},
                    {"type": "PLANNER_RESPONSE", "content": huge},
                ],
            )
            res_planner = run_subagent_model_hook(
                json.dumps(
                    _invoke_payload(
                        role="Codebase Explorer",
                        model="flash",
                        transcript_path=str(t_planner),
                    )
                ),
                home_dir=home,
            )
            self.assertEqual(res_planner.returncode, 0)
            self.assertEqual(json.loads(res_planner.stdout.strip()), {})

            t_tool = _write_transcript(
                root / "large_tool.jsonl",
                [
                    *head,
                    {"type": "TOOL_RESULT", "content": f"HTTP 429 {huge}"},
                ],
            )
            res_tool = run_subagent_model_hook(
                json.dumps(
                    _invoke_payload(
                        role="Codebase Explorer",
                        model="flash",
                        transcript_path=str(t_tool),
                    )
                ),
                home_dir=home,
            )
            self.assertEqual(res_tool.returncode, 0)
            self.assertEqual(json.loads(res_tool.stdout.strip()), {})

    def test_poteto_agent_exempt_even_with_explorer_role_words(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            home = Path(tmp_dir) / "home"
            _write_global_models(home, "how explorer: pro\n")
            transcript = _write_transcript(
                Path(tmp_dir) / "transcript.jsonl",
                [{"type": "USER_INPUT", "content": "Run /how foo"}],
            )
            for role in ("Implement Transcript Miner", "Fix Codebase Explorer"):
                with self.subTest(role=role):
                    res = run_subagent_model_hook(
                        json.dumps(
                            _invoke_payload(
                                role=role,
                                model="flash",
                                type_name="poteto-agent",
                                transcript_path=str(transcript),
                            )
                        ),
                        home_dir=home,
                    )
                    self.assertEqual(res.returncode, 0)
                    self.assertEqual(json.loads(res.stdout.strip()), {})

    def test_teamwork_types_exempt_even_with_explorer_role_words(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            home = Path(tmp_dir) / "home"
            _write_global_models(
                home,
                "how explorer: pro\nwhy investigators: pro\n",
            )
            transcript = _write_transcript(
                Path(tmp_dir) / "transcript.jsonl",
                [{"type": "USER_INPUT", "content": "Run /how foo"}],
            )
            for type_name in (
                "teamwork",
                "teamwork_spec_miner",
                "teamwork_orchestrator",
                "teamwork_reviewer",
            ):
                for role in ("Codebase Explorer", "Bug Investigator"):
                    for model in ("", "flash", "gemini-4-hydrogen-tiered-high"):
                        with self.subTest(
                            type_name=type_name, role=role, model=model
                        ):
                            res = run_subagent_model_hook(
                                json.dumps(
                                    _invoke_payload(
                                        role=role,
                                        model=model,
                                        type_name=type_name,
                                        transcript_path=str(transcript),
                                    )
                                ),
                                home_dir=home,
                            )
                            self.assertEqual(res.returncode, 0)
                            self.assertEqual(json.loads(res.stdout.strip()), {})

    def test_explicit_hydrogen_denies_flash_while_slug_allows_flash(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            home = root / "home"
            transcript = _write_transcript(
                root / "transcript.jsonl",
                [{"type": "USER_INPUT", "content": "/agystack"}],
            )

            explicit_cfg = root / "explicit.md"
            explicit_cfg.write_text(
                "how explorer: Gemini Hydrogen (XHigh)\n", encoding="utf-8"
            )
            res_explicit = run_subagent_model_hook(
                json.dumps(
                    _invoke_payload(
                        role="Codebase Explorer",
                        model="flash",
                        transcript_path=str(transcript),
                    )
                ),
                env={"AGYSTACK_MODELS_PATH": str(explicit_cfg)},
                home_dir=home,
            )
            self.assertEqual(res_explicit.returncode, 0)
            parsed_explicit = json.loads(res_explicit.stdout.strip())
            self.assertEqual(parsed_explicit.get("decision"), "deny")
            self.assertIn(
                'Model="Gemini Hydrogen (XHigh)"', parsed_explicit.get("reason", "")
            )

            slug_cfg = root / "slug.md"
            slug_cfg.write_text(
                "how explorer: gemini-4-hydrogen-high\n", encoding="utf-8"
            )
            res_slug = run_subagent_model_hook(
                json.dumps(
                    _invoke_payload(
                        role="Codebase Explorer",
                        model="flash",
                        transcript_path=str(transcript),
                    )
                ),
                env={"AGYSTACK_MODELS_PATH": str(slug_cfg)},
                home_dir=home,
            )
            self.assertEqual(res_slug.returncode, 0)
            self.assertEqual(json.loads(res_slug.stdout.strip()), {})

    def test_claude_normalization_matches_setup_runtime(self):
        import importlib.util

        hook_spec = importlib.util.spec_from_file_location(
            "pre_tool_subagent_model", SUBAGENT_MODEL_HOOK_SCRIPT
        )
        hook_mod = importlib.util.module_from_spec(hook_spec)
        hook_spec.loader.exec_module(hook_mod)

        setup_path = REPO_ROOT / "skills" / "setup-agystack" / "scripts" / "setup_runtime.py"
        setup_spec = importlib.util.spec_from_file_location("setup_runtime", setup_path)
        setup_mod = importlib.util.module_from_spec(setup_spec)
        setup_spec.loader.exec_module(setup_mod)

        for model in ("claude-4-6", "claude-haiku-3-5"):
            with self.subTest(model=model):
                self.assertIsNone(hook_mod.resolve_invoke_subagent_model(model))
                self.assertIsNone(setup_mod.resolve_invoke_subagent_model(model))

    def test_model_resolution_parity_with_setup_runtime(self):
        import importlib.util

        hook_spec = importlib.util.spec_from_file_location(
            "pre_tool_subagent_model", SUBAGENT_MODEL_HOOK_SCRIPT
        )
        hook_mod = importlib.util.module_from_spec(hook_spec)
        hook_spec.loader.exec_module(hook_mod)

        setup_path = REPO_ROOT / "skills" / "setup-agystack" / "scripts" / "setup_runtime.py"
        setup_spec = importlib.util.spec_from_file_location("setup_runtime", setup_path)
        setup_mod = importlib.util.module_from_spec(setup_spec)
        setup_spec.loader.exec_module(setup_mod)

        self.assertEqual(
            hook_mod._EXPLICIT_MODEL_RE.pattern,
            setup_mod._EXPLICIT_INVOKE_SUBAGENT_MODEL_RE.pattern,
        )
        self.assertEqual(
            hook_mod.resolve_invoke_subagent_model("gemini-4-argon-high"),
            "inherit",
        )

        cases = [
            "inherit",
            "flash_lite",
            "flash",
            "pro",
            *(
                f"Gemini {family} ({level})"
                for family in ("Helium", "Hydrogen", "Neon")
                for level in ("Low", "Medium", "High", "XHigh")
            ),
            *(f"Gemini Carbon ({level})" for level in ("Low", "Medium", "High")),
            "Orchestrator (Neon)",
            "Orchestrator (Carbon)",
            "gemini-4-neon-high",
            "gemini-4-neon-xhigh",
            "gemini-4-carbon-medium",
            "gemini-4-hydrogen-high",
            "gemini-4-helium-medium",
            "gemini-4-argon-high",
            "orchestrator",
            "gemini-pro-orchestrator-neon",
            "gemini-pro-orchestrator-carbon",
            "flash-lite",
            "claude-opus-4-6",
            "",
            "   ",
            "Gemini Carbon (XHigh)",
            "Gemini Neon (Ultra)",
            "Gemini Helium (Ultra)",
            "Orchestrator (High)",
            "Orchestrator (Hydrogen)",
            "gemini neon (high)",
            "orchestrator (neon)",
            "unknown-model",
            "claude-4-6",
            "claude-haiku-3-5",
        ]
        for model in cases:
            with self.subTest(model=model):
                self.assertEqual(
                    hook_mod.resolve_invoke_subagent_model(model),
                    setup_mod.resolve_invoke_subagent_model(model),
                )

    def test_session_scope_rejects_hyphenated_commands_and_paths(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            home = root / "home"
            _write_global_models(home, "how explorer: pro\n")
            for idx, content in enumerate(
                ("/how-to", "/loop-engine", "/correct-spelling", "/tmp/how/doc")
            ):
                with self.subTest(content=content):
                    transcript = _write_transcript(
                        root / f"unrelated_{idx}.jsonl",
                        [{"type": "USER_INPUT", "content": content}],
                    )
                    res = run_subagent_model_hook(
                        json.dumps(
                            _invoke_payload(
                                role="Codebase Explorer",
                                model="flash",
                                transcript_path=str(transcript),
                            )
                        ),
                        home_dir=home,
                    )
                    self.assertEqual(res.returncode, 0)
                    self.assertEqual(json.loads(res.stdout.strip()), {})


if __name__ == "__main__":
    unittest.main()

