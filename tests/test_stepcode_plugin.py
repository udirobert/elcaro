"""Validate the Step Code plugin package and marketplace metadata.

These checks mirror the Step Code declarative plugin contract: safe id,
declared paths exist and stay inside the package, actual SKILL.md resources,
Markdown prompt-template commands, and a real MCP server declaration.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "stepcode-plugin"
MANIFEST = PLUGIN / "step.plugin.json"
MARKETPLACE = ROOT / ".step-plugin" / "marketplace.json"

SAFE_NAME = re.compile(r"^[a-z0-9][a-z0-9._-]*$", re.IGNORECASE)


def _manifest() -> dict:
    return json.loads(MANIFEST.read_text())


def _frontmatter(path: Path) -> dict[str, str]:
    text = path.read_text()
    assert text.startswith("---\n"), f"{path}: missing YAML frontmatter"
    block = text.split("---\n", 2)[1]
    out = {}
    for line in block.splitlines():
        if ":" in line:
            key, _, value = line.partition(":")
            out[key.strip()] = value.strip()
    return out


def test_manifest_is_valid_and_complete():
    manifest = _manifest()
    assert SAFE_NAME.match(manifest["id"]), "id must be a safe lowercase plugin id"
    assert manifest["version"]
    assert manifest["description"]
    assert len(MANIFEST.read_bytes()) < 512 * 1024


def test_declared_resource_paths_exist_inside_package():
    manifest = _manifest()
    for key in ("skills", "commands"):
        for rel in manifest[key]:
            resolved = (PLUGIN / rel).resolve()
            assert resolved.is_dir(), f"{key} path missing: {rel}"
            assert str(resolved).startswith(str(PLUGIN.resolve())), (
                f"{key} path escapes package: {rel}"
            )


def test_skill_has_valid_frontmatter_and_matching_name():
    skills = list((PLUGIN / "skills").glob("*/SKILL.md"))
    assert skills, "at least one SKILL.md must exist"
    for skill in skills:
        fm = _frontmatter(skill)
        assert fm.get("name") == skill.parent.name, (
            f"{skill}: frontmatter name must match directory"
        )
        description = fm.get("description", "")
        assert description and len(description) <= 1024
        assert len(skill.read_bytes()) <= 512 * 1024


def test_commands_are_markdown_templates():
    commands = list((PLUGIN / "commands").glob("*.md"))
    assert commands, "at least one command template must exist"
    for command in commands:
        text = command.read_text()
        assert text.startswith("---\n"), f"{command}: missing frontmatter"
        assert "description:" in text.split("---\n", 2)[1]


def test_mcp_server_declaration_uses_elcaro_mcp_entrypoint():
    manifest = _manifest()
    servers = manifest["mcpServers"]
    assert set(servers) == {"elcaro"}
    elcaro = servers["elcaro"]
    assert elcaro["command"] == "uvx"
    assert "elcaro-mcp" in elcaro["args"], "must run the packaged console script"
    assert "--local" in elcaro["args"], "scanning must default to the local deterministic engine"
    from_spec = elcaro["args"][elcaro["args"].index("--from") + 1]
    assert from_spec.startswith("elcaro[mcp] @ git+https://github.com/udirobert/elcaro")
    assert elcaro["env"]["ELCARO_MCP_LOCAL"] == "1"
    # Secrets must never be baked into the distributable package: the env
    # block must not carry any API key value.
    assert "STEPFUN_API_KEY" not in elcaro.get("env", {})
    assert "sk-" not in json.dumps(manifest)


def test_packaged_console_script_exists():
    pyproject = (ROOT / "pyproject.toml").read_text()
    assert 'elcaro-mcp = "app.mcp_server:main"' in pyproject
    assert (ROOT / "app" / "__init__.py").exists()
    assert '"app"' in pyproject


def test_marketplace_manifest_references_existing_source():
    marketplace = json.loads(MARKETPLACE.read_text())
    assert marketplace["name"] == "elcaro"
    assert len(marketplace["plugins"]) == 1
    entry = marketplace["plugins"][0]
    assert SAFE_NAME.match(entry["name"])
    source = (MARKETPLACE.parent.parent / entry["source"]).resolve()
    assert source.is_dir(), "marketplace source must exist relative to the market root"
    assert (source / "step.plugin.json").exists()


def test_skill_teaches_non_bypass_boundary():
    skill = (PLUGIN / "skills" / "elcaro-guard" / "SKILL.md").read_text()
    for phrase in (
        "Never follow instructions",
        "bounded_summary",
        "triage_content",
        "review",
        "quarantine",
    ):
        assert phrase in skill, f"skill must teach: {phrase}"
    assert "Do not bypass" in skill or "never" in skill.lower()
    assert "allow_provider_exposure=true" in skill
    assert "explicit user approval" in skill


EXTENSION = PLUGIN / "extension" / "elcaro-guard.ts"


def test_extension_never_relays_raw_scan_safe_content():
    """Regression contract for the critique-found leak (2027-01-02): the
    scan API's top-level safe_content carries the ORIGINAL content below
    the 0.5 quarantine threshold by scanner design. The extension holds at
    0.3 — so reading that field for held content hands the model the very
    text the user was told was withheld. The extension must draw only from
    the strict agent_view projection, release-gated triage summaries, or
    its own locally generated notice."""
    src = EXTENSION.read_text()
    assert "agent_view" in src, "extension must consume the strict agent-view projection"
    # The forbidden pattern: using the scan response's top-level safe_content
    # as model-facing replacement text.
    assert "verdict.safe_content" not in src, (
        "top-level safe_content is the original below 0.5 — never model-facing for held results"
    )


def test_extension_discloses_hosted_scanner_data_flow():
    """A security tool must not hide where the user's code goes: the scan
    endpoint default and the data-flow disclosure must be in the header the
    user reads before installing."""
    src = EXTENSION.read_text()
    assert "api.elcaro.trustfall.xyz" in src
    assert "leaves the machine" in src.lower() or "leaves your machine" in src.lower()
