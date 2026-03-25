[English](README.md) | [繁體中文](README.zh.md)

# Prompt Router

A Claude Code skill that acts as a universal input preprocessor. It scans all available tools — skills, commands, agents, MCP servers, SDK clients, CLIs, and system binaries — then fixes messy or abbreviated requests, decomposes compound goals, and orchestrates sequential or parallel skill invocations to achieve complex multi-step objectives.

## Features

- Dynamic tool inventory scan across 9 categories: Skills, Commands, Agents, MCP Servers, SDK Clients, CLIs, Services, System Tools, and Core Modules
- Input normalization: fixes typos, clarifies abbreviations, and flags references to non-existent tools
- Multi-stage execution plan design with parallel and sequential stage support
- Cold skill discovery via `match_skill.py` when no hot match is found in the system prompt
- Transparent routing: always states what was matched and why before executing
- Workshop-first tool priority: purpose-built tools always preferred over system fallbacks
- Single-goal fast path: if the input maps to exactly one tool, skips plan presentation and executes immediately

## Usage

```
/prompt-router
```

Trigger phrases: "/r", "route this", "幫我處理", "幫我弄", or any messy, abbreviated, or multi-part request that needs clarification before execution.

```
/r 查一下 react query v5 然後寫個使用範例
/r debug this and do a code review after
/r 記帳 NT$300 咖啡 然後看今天預算
```

## How It Works

The router follows a five-stage FSM: SCAN (build tool inventory) → PARSE (fix input and decompose goals) → PLAN (map goals to optimal tools and sequence stages) → PRESENT (show the plan for multi-stage requests) → EXECUTE (invoke skills, CLIs, agents, or MCP sequentially). Single-goal requests skip the plan presentation and route immediately. The router never invokes itself recursively.

## Requirements

- Claude Code CLI
- `~/.claude/skills/prompt-router/scripts/scan_inventory.py` — tool inventory scanner
- `~/.claude/skills/skill-proxy/scripts/match_skill.py` — cold skill discovery

## License

MIT
