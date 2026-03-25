---
name: prompt-router
description: >-
  This skill should be used when the user prefixes with "/r", "route this", "幫我處理", "幫我弄", or sends a messy/abbreviated request that needs clarification before execution. Universal input preprocessor with full tool awareness — scans skills, MCP, commands, agents, SDK, CLI, services to build an optimal multi-stage execution plan. Fixes typos, clarifies intent, and orchestrates sequential skill invocations to achieve complex goals that require multiple skills working together.
version: 0.2.0
user-invocable: true
argument-hint: "<any messy prompt — typos and abbreviations welcome>"
io:
  input:
    - mime: "text/plain"
      description: "Raw user prompt to route"
  output:
    - mime: "text/markdown"
      description: "Routed execution result"
---

# Prompt Router

Universal input preprocessor. Scan all available tools → fix messy input → design
multi-stage execution plan → invoke skills sequentially to achieve complex goals.

## Agent Delegation

This skill runs entirely in main context. No sub-agent — routing must be instant.

## FSM

```
SCAN ──► PARSE ──► PLAN ──► PRESENT ──► EXECUTE
(tools)   (fix)   (stages)  (confirm)   (sequential skill invocation)
```

## Step 1: SCAN — Dynamic Tool Inventory

Run the inventory scanner to see all available weapons:

```bash
~/.local/bin/python3 ${CLAUDE_SKILL_DIR}/scripts/scan_inventory.py
```

This returns a compact summary (~3KB) of **8 tool categories** (all counts are
dynamic — the script scans the filesystem each time):

1. **Skills** — Claude Code skills with descriptions
2. **Commands** — Slash commands (`/dev`, `/pm`, `/r`, etc.)
3. **Agents** — Sub-agent types (worker, explorer, reviewer, etc.)
4. **MCP Servers** — Protocol-accessible services
5. **SDK Clients** — Python SDK for all workshop services
6. **CLIs** — Command-line interfaces (core modules + stations)
7. **Services** — Running workshop services
8. **System Tools** — Globally installed CLI (brew, dmg, system) + GUI apps
9. **Core Modules** — Module status from system-map (`[ok]`/`[dev]`/`[skeleton]`)

### Tool Selection Priority (high → low)

```
Workshop tools (Skills > CLI > SDK > MCP > Commands > Agents > Services)
  ↓ no match
System Tools (brew CLI, global binaries, GUI apps)
```

Workshop tools are purpose-built for this ecosystem and always preferred.
System tools are fallback — powerful but less integrated.

Also reference the skill descriptions already visible in the system prompt for
richer matching context.

## Step 2: PARSE — Fix & Extract Intent

From the raw `$ARGUMENTS`:

1. **Fix** — Typos, missing chars, mixed language fragments
2. **Decompose** — Break compound requests into discrete goals
3. **Identify tool references** — Map any mentioned `/slash`, skill names, or tool
   names to their actual inventory entries (catch misspellings)
4. **Flag impossible** — If a referenced tool doesn't exist, note it

Output: A clean list of 1-N discrete goals.

## Step 3: PLAN — Multi-Stage Execution Design

Map each goal to the best tool(s), then sequence them into stages.

**Cold skill discovery**: Most skill descriptions are stripped to save tokens.
If no hot skill matches the goal, search cold skills:

```bash
~/.local/bin/python3 ~/.claude/skills/skill-proxy/scripts/match_skill.py "user goal here"
```

This returns top matches with scores. Use score >= 8 results for routing.

### Tool Selection Priority

For each goal, select the optimal tool type:

| Need | Best Tool | Example |
|------|-----------|---------|
| Complex multi-step workflow | Skill (via Skill tool) | forge, maestro, smart-search |
| Structured data CRUD | CLI (via Bash) | `~/.local/bin/finance transactions list`, `~/.local/bin/intelflow reports create` |
| Service integration | SDK (via Bash/python) | `workshop.clients.capture` |
| External protocol access | MCP (via mcpproxy) | memvault, Playwright, DeepWiki |
| Quick slash operation | Command | `/pm:status`, `/changelog` |
| Background parallel work | Agent (via Agent tool) | worker, explorer, researcher |
| Media processing | System Tool (via Bash) | `ffmpeg`, `sox`, `magick` |
| Doc conversion | System Tool (via Bash) | `pandoc`, `marker` |
| GUI app automation | System Tool + macOS skill | Xcode, OBS Studio |

### Stage Design

```
Stage 1: [tool A]  ← independent prep / research
Stage 2: [tool B] + [tool C]  ← parallel if independent
Stage 3: [tool D]  ← depends on Stage 2 output
```

Rules:
- **Independent goals → parallel** (multiple Agent tool calls in one response)
- **Dependent goals → sequential stages** (each stage waits for prior)
- **One Skill per stage** (constraint: only one Skill tool invocation per stage)
- **CLI/SDK/Agent can run alongside Skill** in same stage (different tool types)
- **If 1 goal maps to 1 skill → single stage, no ceremony**

### Common Patterns

| User Intent | Plan |
|------------|------|
| "制定計劃拆分任務並行開發" | S1: `/brainstorming` → S2: `/blueprint` → S3: `/forge` |
| "查一下然後寫報告" | S1: `/smart-search` → S2: `/content-writer` |
| "記帳然後看預算" | S1: `finance` CLI create → S2: `finance` CLI budget |
| "建新模組全套" | S1: `/blueprint` → S2: `/forge` (backend) → S3: `/forge` (SDK+CLI+MCP) |
| "幫我 debug 這個然後做 code review" | S1: `/four-step-debug` → S2: `/simplify` |

## Step 4: PRESENT — Show the Plan

Output the execution plan clearly:

```
📋 執行計劃（N 階段）

原始輸入: <raw input>
修正後: <fixed input>

Stage 1: <goal> → <tool> <refined args>
Stage 2: <goal> → <tool> <refined args>  [depends: S1]
Stage 3: <goal> → <tool> <refined args>  [parallel with S2]
```

- **1 stage → skip confirmation, execute immediately**
- **2+ stages → present plan, then execute sequentially**
- If user's original intent maps cleanly to a single existing tool, don't
  over-engineer — just invoke it with a better prompt

## Step 5: EXECUTE — Sequential Stage Invocation

For each stage in order:

1. **Skill** → `Skill(skill: "<name>", args: "<refined prompt>")`
2. **CLI** → `Bash(command: "<cli command>")`
3. **Agent** → `Agent(subagent_type: "<type>", prompt: "<task>")`
4. **MCP** → `mcp__mcpproxy__retrieve_tools` to discover, then `call_tool_{read,write,destructive}` to invoke

Between stages, carry forward any relevant output as context for the next stage.

## Rules

- **Skill trigger match → invoke skill, don't DIY** — If user input matches a skill's
  trigger words (e.g. "記得/記住" → memvault, "搜尋/查一下" → smart-search), invoke
  that skill immediately. Never handle the task inline when a matching skill exists.
- **Speed** — Single-goal requests: scan + route in one step, no plan presentation
- **Preserve intent** — Reformulate for clarity, never add scope
- **Catch misfires** — If user references a non-existent tool or wrong tool name,
  suggest the closest match from inventory
- **No infinite recursion** — Never invoke prompt-router from within prompt-router
- **Transparent** — Always state what was matched and why before executing
- **Module awareness** — If user references a `[skeleton]` module, warn that it has
  no SDK/CLI/API yet. Suggest alternatives or offer to build it via `/forge`
