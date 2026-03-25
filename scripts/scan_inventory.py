#!/usr/bin/env python3
"""Scan all available tools and produce a compact inventory for prompt-router.

Output: grouped summary of skills, commands, agents, MCP servers, SDK clients, CLIs.
Target: <3KB output to minimize context cost.
"""

import json
from pathlib import Path

SKILLS_DIR = Path.home() / ".claude" / "skills"
COMMANDS_DIR = Path.home() / ".claude" / "commands"
AGENTS_DIR = Path.home() / ".claude" / "agents"
SDK_DIR = Path.home() / "workshop" / "libs" / "python" / "src" / "workshop" / "clients"
CORE_CLI_DIR = Path.home() / "workshop" / "core" / "cli"
STATIONS_DIR = Path.home() / "workshop" / "stations"
MCP_CONFIG = Path.home() / ".mcpproxy" / "mcp_config.json"
SERVICES_PY = Path.home() / "workshop" / "scripts" / "workshop_services.py"
SYSMAP_BASELINE = Path.home() / ".claude" / "skills" / "system-map" / ".baseline"
SYSMAP_SKILL = Path.home() / ".claude" / "skills" / "system-map" / "SKILL.md"


def scan_skills() -> list[str]:
    """Extract skill names + one-line purpose from SKILL.md frontmatter."""
    results = []
    for d in sorted(SKILLS_DIR.iterdir()):
        skill_md = d / "SKILL.md"
        if not skill_md.exists():
            continue
        name = d.name
        # Extract first sentence of description from frontmatter
        desc = ""
        in_fm = False
        in_desc = False
        for line in skill_md.read_text(errors="ignore").splitlines()[:30]:
            if line.strip() == "---":
                if not in_fm:
                    in_fm = True
                    continue
                else:
                    break
            if in_fm and line.startswith("description:"):
                desc = line.split(":", 1)[1].strip().strip('"').strip(">").strip()
                in_desc = True
                continue
            if in_desc and line.startswith("  "):
                desc += " " + line.strip()
                continue
            if in_desc:
                in_desc = False
        # Truncate to first meaningful phrase
        for sep in [".", "。", ",", "，"]:
            if sep in desc:
                desc = desc[: desc.index(sep)]
                break
        desc = desc[:60].strip()
        results.append(f"  {name}: {desc}")
    return results


def scan_commands() -> list[str]:
    results = []
    if not COMMANDS_DIR.exists():
        return results
    for f in sorted(COMMANDS_DIR.iterdir()):
        if f.suffix == ".md":
            name = f.stem
            # Read first line after frontmatter for description
            desc = ""
            lines = f.read_text(errors="ignore").splitlines()
            in_fm = False
            for line in lines[:10]:
                if line.strip() == "---":
                    in_fm = not in_fm
                    continue
                if not in_fm and "description:" in line:
                    desc = line.split(":", 1)[1].strip().strip('"')[:50]
                    break
            results.append(f"  /{name}: {desc}")
        elif f.is_dir():
            # Command group (e.g., pm/)
            subs = [s.stem for s in sorted(f.glob("*.md"))]
            results.append(f"  /{f.name}: [{', '.join(subs)}]")
    return results


def scan_agents() -> list[str]:
    results = []
    if not AGENTS_DIR.exists():
        return results
    for f in sorted(AGENTS_DIR.glob("*.md")):
        name = f.stem
        model = "?"
        for line in f.read_text(errors="ignore").splitlines()[:15]:
            if "model:" in line.lower():
                model = line.split(":", 1)[1].strip()
                break
        results.append(f"  {name} ({model})")
    return results


def scan_mcp() -> list[str]:
    results = []
    if not MCP_CONFIG.exists():
        return results
    try:
        cfg = json.loads(MCP_CONFIG.read_text())
        servers = cfg.get("mcpServers", cfg.get("servers", []))
        if isinstance(servers, list):
            for s in sorted(servers, key=lambda x: x.get("name", "")):
                name = s.get("name", "?")
                enabled = s.get("enabled", True)
                if enabled:
                    results.append(f"  {name}")
        elif isinstance(servers, dict):
            for name in sorted(servers.keys()):
                results.append(f"  {name}")
    except Exception:
        results.append("  (config parse error)")
    return results


def scan_sdk() -> list[str]:
    results = []
    if not SDK_DIR.exists():
        return results
    for f in sorted(SDK_DIR.glob("*.py")):
        if f.name.startswith("_"):
            continue
        results.append(f"  {f.stem}")
    return results


def scan_cli() -> list[str]:
    results = []
    # Core module CLIs
    if CORE_CLI_DIR.exists():
        for f in sorted(CORE_CLI_DIR.glob("*.py")):
            if f.name.startswith("_"):
                continue
            results.append(f"  core/{f.stem}")
    # Station CLIs
    if STATIONS_DIR.exists():
        for d in sorted(STATIONS_DIR.iterdir()):
            cli_dir = d / "cli"
            if cli_dir.exists():
                results.append(f"  station/{d.name}")
    return results


def scan_services() -> list[str]:
    """Extract service names from workshop_services.py SERVICES list of dicts."""
    results = []
    if not SERVICES_PY.exists():
        return results
    import re

    text = SERVICES_PY.read_text(errors="ignore")
    for m in re.finditer(r'"name":\s*"([^"]+)"', text):
        results.append(f"  {m.group(1)}")
    return results


def scan_system_tools() -> list[str]:
    """Check for useful global tools (brew, dmg-installed, system CLI)."""
    import shutil

    # Curated list: (binary_name, category_hint)
    # Only report tools that actually exist on this machine
    KNOWN_TOOLS = [
        # Media
        ("ffmpeg", "media"),
        ("sox", "audio"),
        ("magick", "image"),
        ("convert", "image"),
        ("exiftool", "metadata"),
        # Documents
        ("pandoc", "doc-convert"),
        ("wkhtmltopdf", "html-to-pdf"),
        ("marker", "pdf-to-md"),
        ("mmdc", "mermaid-diagram"),
        # Dev
        ("docker", "container"),
        ("gh", "github"),
        ("jq", "json"),
        ("yq", "yaml"),
        ("fzf", "fuzzy-find"),
        ("rg", "search"),
        ("delta", "git-diff"),
        ("ast-grep", "code-search"),
        ("hyperfine", "benchmark"),
        # AI / ML
        ("ollama", "llm"),
        ("mlx_lm", "mlm"),
        # Network
        ("curl", "http"),
        ("wget", "download"),
        ("httpie", "http"),
        ("mkcert", "tls"),
        # System
        ("htop", "process"),
        ("btop", "monitor"),
        ("dust", "disk"),
        ("duf", "disk"),
        ("bat", "file-viewer"),
        ("eza", "ls"),
        ("zoxide", "cd"),
        ("tmux", "terminal-mux"),
        # JS / Node
        ("node", "js-runtime"),
        ("bun", "js-runtime"),
        ("deno", "js-runtime"),
        ("pnpm", "js-pkg"),
        # Python
        ("uv", "py-pkg"),
        ("ruff", "py-lint"),
        # Browsers / Automation
        ("playwright", "browser-auto"),
        ("chrome-cli", "chrome-ctl"),
    ]

    results = []
    for binary, cat in KNOWN_TOOLS:
        path = shutil.which(binary)
        if path:
            results.append(f"  {binary} ({cat}) → {path}")
    # Also scan /Applications for notable .app bundles
    apps_dir = Path("/Applications")
    if apps_dir.exists():
        notable = [
            "OBS Studio",
            "Figma",
            "Xcode",
            "Docker",
            "Visual Studio Code",
            "Cursor",
            "Blender",
        ]
        for app_name in notable:
            if (apps_dir / f"{app_name}.app").exists():
                results.append(f"  {app_name}.app (gui)")
    return results


def scan_module_status() -> list[str]:
    """Extract core module status from system-map SKILL.md (production/dev/skeleton)."""
    results = []
    if not SYSMAP_SKILL.exists():
        return results
    in_table = False
    for line in SYSMAP_SKILL.read_text(errors="ignore").splitlines():
        if "| Module" in line and "Phase" in line:
            in_table = True
            continue
        if in_table and line.startswith("|--"):
            continue
        if in_table and line.startswith("|"):
            parts = [p.strip() for p in line.split("|") if p.strip()]
            if len(parts) >= 3:
                name, _domain, status = parts[0], parts[1], parts[2]
                # Compact: ✅=ok ⚙️=dev 🏗=skeleton
                tag = "ok" if "✅" in status else "dev" if "⚙" in status else "skeleton"
                results.append(f"  {name} [{tag}]")
        elif in_table and not line.startswith("|"):
            break
    return results


def main():
    sections = [
        ("Skills", scan_skills),
        ("Commands", scan_commands),
        ("Agents", scan_agents),
        ("MCP Servers", scan_mcp),
        ("SDK Clients", scan_sdk),
        ("CLIs", scan_cli),
        ("Services", scan_services),
        ("System Tools", scan_system_tools),
        ("Core Modules", scan_module_status),
    ]

    for title, scanner in sections:
        items = scanner()
        print(f"\n=== {title} ({len(items)}) ===")
        for item in items:
            print(item)


if __name__ == "__main__":
    main()
