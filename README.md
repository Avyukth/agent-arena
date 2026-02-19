# Agent Arena

Comprehensive comparison of 8 AI coding agents — built from binary decompilation, source analysis, and deep documentation research.

**Live**: [agent.mouchak.ai](https://agent.mouchak.ai)

## Tools Compared

| Agent | Runtime | Source |
|-------|---------|--------|
| Claude Code 2.1.47 | Bun standalone (184 MB) | Anthropic |
| OpenAI Codex 0.104.0 | Rust native (74 MB) | OpenAI |
| Factory Droid 0.58.0 | Bun standalone (96 MB) | Factory |
| Sourcegraph Amp | Bun standalone (82 MB) | Sourcegraph |
| Gemini CLI 0.25.2 | Node.js interpreted (18 MB) | Google |
| Pi Coding Agent (TS) | Node/Bun | badlogic/pi-mono |
| Pi Agent Rust | Rust native (~15 MB) | Dicklesworthstone |
| OpenCode | Bun | anomalyco/opencode |

## What's Covered

- **Architecture** — runtime, binary size, delivery, source availability
- **Tool Registry** — 12 semantic categories (A–L), every tool from all 8 agents with exact names
- **Provider Support** — 1 to 75+ LLM providers per tool
- **Sandbox / Security** — Seatbelt, Landlock, seccomp, Docker, WASM
- **Hook Systems** — 0 to 14 lifecycle events per tool
- **Memory Systems** — auto-write, two-phase pipeline, hierarchical discovery
- **Multi-Agent** — sub-agents, collab tools, A2A, cloud tasks
- **Slash Commands** — ~30–35 per tool
- **Telemetry** — what phones home, what doesn't
- **Feature Flags** — Codex's 12-flag system

## Files

| File | Description |
|------|-------------|
| `index.html` | Interactive dashboard (single-file, no dependencies) |
| `COMPARISON.md` | Full text comparison (15 sections) |
| `CNAME` | Custom domain for GitHub Pages |

## License

MIT License — Copyright (c) 2025 Subhrajit Makur. All rights reserved.
