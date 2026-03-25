[English](README.md) | [繁體中文](README.zh.md)

# Prompt Router（提示路由器）

一個作為通用輸入前處理器的 Claude Code Skill。掃描所有可用工具——Skills、Commands、Agents、MCP Servers、SDK Clients、CLI、系統工具——修正凌亂或縮寫的輸入，拆解複合目標，並編排序列或平行的 Skill 呼叫以完成複雜的多步驟任務。

## 功能特色

- 跨 9 個類別的動態工具清單掃描：Skills、Commands、Agents、MCP Servers、SDK Clients、CLI、Services、System Tools、Core Modules
- 輸入標準化：修正拼字錯誤、澄清縮寫、標記不存在工具的引用
- 多階段執行計劃設計，支援平行與序列階段
- 透過 `match_skill.py` 進行冷搜尋，找到系統提示中未出現的 Skill
- 透明路由：執行前總是說明匹配了什麼工具、原因為何
- Workshop 優先工具選擇：專用工具永遠優先於系統備選
- 單一目標快速路徑：若輸入對應單一工具，跳過計劃展示直接執行

## 使用方式

```
/prompt-router
```

觸發詞：「/r」、「route this」、「幫我處理」、「幫我弄」，或任何凌亂、縮寫、多部分的請求，需要在執行前釐清意圖。

```
/r 查一下 react query v5 然後寫個使用範例
/r debug this and do a code review after
/r 記帳 NT$300 咖啡 然後看今天預算
```

## 運作原理

路由器遵循五階段狀態機：SCAN（建立工具清單）→ PARSE（修正輸入並拆解目標）→ PLAN（將目標對應至最佳工具並排序階段）→ PRESENT（多階段請求展示執行計劃）→ EXECUTE（依序呼叫 Skill、CLI、Agent 或 MCP）。單一目標請求跳過計劃展示直接路由。路由器不會遞迴呼叫自身。

## 系統需求

- Claude Code CLI
- `~/.claude/skills/prompt-router/scripts/scan_inventory.py` — 工具清單掃描器
- `~/.claude/skills/skill-proxy/scripts/match_skill.py` — 冷搜尋 Skill 比對器

## 授權

MIT
