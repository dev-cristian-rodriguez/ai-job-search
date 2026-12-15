"""The skill and the cron prompt are what Hermes loads: keep them loadable."""

import re
import subprocess
import sys
from pathlib import Path

HERMES = Path(__file__).resolve().parents[1]
SKILL = HERMES / "skills" / "job-hunter" / "SKILL.md"


def frontmatter(text: str) -> dict[str, str]:
    match = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    assert match, "SKILL.md must start with a --- frontmatter block"
    return dict(re.findall(r"^(\w+):\s*(.+)$", match.group(1), re.M))


def test_skill_frontmatter():
    meta = frontmatter(SKILL.read_text())
    assert meta["name"] == "job-hunter"
    assert 0 < len(meta["description"].strip('"')) <= 100


def test_skill_references_exist():
    text = SKILL.read_text()
    for ref in set(re.findall(r"references/[\w-]+\.md", text)):
        assert (SKILL.parent / ref).is_file(), ref


def test_skill_only_uses_existing_cli_commands():
    sys.path.insert(0, str(HERMES / "scripts"))
    import backend_client

    commands = set(backend_client.build_parser()._subparsers._group_actions[0].choices)
    used = set(re.findall(r"`job-hunter ([a-z-]+)", SKILL.read_text())) | set(
        re.findall(r"^\s*job-hunter ([a-z-]+)", SKILL.read_text(), re.M)
    )
    assert used, "no job-hunter commands found in SKILL.md"
    assert used <= commands, used - commands


def test_cron_prompt_extracts_like_install_sh():
    prompt = subprocess.run(
        "sed -n '/^<!-- prompt:start -->$/,/^<!-- prompt:end -->$/p' cron/daily-job-check.md | sed '1d;$d'",
        shell=True, cwd=HERMES, capture_output=True, text=True, check=True,
    ).stdout
    assert prompt.startswith("Run the job-hunter skill")
    assert "Send nothing" in prompt and "sed -n" not in prompt
