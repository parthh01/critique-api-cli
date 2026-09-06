"""The repo doubles as the distribution point for the agent skill: keep the
skills.sh layout and the Claude Code plugin/marketplace manifests consistent."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "create-critique-apis"


def _frontmatter(text):
    assert text.startswith("---\n"), "SKILL.md must start with YAML frontmatter"
    body = text.split("---\n", 2)[1]
    return dict(line.split(":", 1) for line in body.splitlines() if ":" in line)


def test_skill_folder_has_the_files_agents_need():
    assert (SKILL / "SKILL.md").is_file()
    assert (SKILL / "references" / "api-contract.md").is_file()
    assert (SKILL / "agents" / "openai.yaml").is_file()
    front = _frontmatter((SKILL / "SKILL.md").read_text())
    assert front["name"].strip() == "create-critique-apis"
    assert front["description"].strip()


def test_plugin_and_marketplace_manifests_agree():
    plugin = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text())
    marketplace = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text())
    assert plugin["name"] == "critique"
    assert marketplace["name"] == "critique-labs"
    [entry] = marketplace["plugins"]
    assert entry["name"] == plugin["name"]
    assert entry["source"] == "./", "the repo root is the plugin root"
    assert entry["version"] == plugin["version"], "bump both on every skill change"
    assert marketplace["description"]


def test_readme_advertises_the_install_commands():
    readme = (ROOT / "README.md").read_text()
    assert "npx skills add parthh01/critique-api-cli" in readme
    assert "/plugin marketplace add parthh01/critique-api-cli" in readme
    assert "/plugin install critique@critique-labs" in readme
