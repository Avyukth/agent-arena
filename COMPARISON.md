# AI Coding Agent Comparison — 8 Tools

**Date**: 2026-02-19
**Tools**: Claude Code 2.1.47, OpenAI Codex 0.104.0-alpha, Factory Droid 0.58.0, Sourcegraph Amp, Google Gemini CLI 0.25.2, Pi Coding Agent (TS), Pi Agent Rust, OpenCode

---

## 1. Architecture

| | Claude Code | Codex | Factory | Amp | Gemini CLI | Pi (TS) | Pi (Rust) | OpenCode |
|--|------------|-------|---------|-----|------------|---------|-----------|----------|
| **Language** | TypeScript | **Rust** | TypeScript | TypeScript | TypeScript | TypeScript | **Rust** | TypeScript |
| **Runtime** | Bun (JSC) | Native | Bun (JSC) | Bun (JSC) | **Node.js** | Node/Bun | Native | Bun |
| **Binary** | 184 MB | 74 MB CLI | 96 MB | 82 MB | **18 MB** (npm) | npm pkg | **~8-15 MB** | npm/homebrew |
| **GUI** | TUI | Electron + TUI | TUI | TUI | TUI (Ink/React) | TUI | TUI | TUI + **Tauri desktop** |
| **Source** | Public (`anthropics/claude-code`) | Public (`openai/codex`) | Closed | Public (`sourcegraph/amp`) | Public (`google-gemini/gemini-cli`) | Public (`badlogic/pi-mono`) | Public | Public (`anomalyco/opencode`) |
| **License** | Custom (Anthropic) | Apache-2.0 | Proprietary | Apache-2.0 | Apache-2.0 | MIT/Apache-2.0 | MIT/Apache-2.0 | MIT |
| **Delivery** | `curl\|bash` / npm | DMG | `curl\|sh` | `curl\|bash` / npm | **npm only** | npm only | `cargo install` | `curl\|bash` / npm / brew / docker |

### Runtime Families
- **Bun standalone binary**: Claude Code, Factory, Amp, OpenCode (identical Mach-O layout, `__BUN` segment)
- **Rust native**: Codex, Pi Rust (compiled, stripped, smallest native binaries)
- **Node.js interpreted**: Gemini CLI (`#!/usr/bin/env node`, NOT a standalone binary), Pi TS
- **Hybrid**: Codex (Rust CLI + Electron desktop)

---

## 2. Complete Tool Registry — Semantic Grouping

Every tool from all 8 agents, grouped by function. `—` = not available. `(via shell)` = no dedicated tool, done through the shell tool.

---

### A. FILE OPERATIONS

#### A1. Read File

| Agent | Tool Name | Notes |
|-------|-----------|-------|
| Claude Code | `Read` | Supports images, PDFs (page ranges), notebooks, line offset/limit |
| Codex | `read_file` | Line numbers; slice and indentation-aware block modes |
| Factory | _(via shell)_ | No dedicated tool |
| Amp | `ReadTool` (`read_file`) | — |
| Gemini CLI | `ReadFileTool` (`read_file`) | Single file read |
| Gemini CLI | `ReadManyFilesTool` (`read_many_files`) | **Batch read** — multiple files at once |
| Pi (TS) | `read` / `readTool` | Image support |
| Pi (Rust) | `read` | `offset`, `limit`, image support |
| OpenCode | _(via shell)_ | No dedicated tool |

#### A2. Write File (Create / Overwrite)

| Agent | Tool Name | Notes |
|-------|-----------|-------|
| Claude Code | `Write` | Full file overwrite; diff preview before changes |
| Codex | `apply_patch` | Unified patch tool handles create too |
| Factory | `ApplyPatch` | Unified patch tool |
| Amp | `WriteTool` (`write_file`) | — |
| Gemini CLI | `WriteFileTool` (`write_file`) | Create or overwrite |
| Pi (TS) | `write` / `writeTool` | — |
| Pi (Rust) | `write` | — |
| OpenCode | `write` | Create or overwrite |

#### A3. Edit File (Surgical Replacement)

| Agent | Tool Name | Notes |
|-------|-----------|-------|
| Claude Code | `Edit` | Exact string replacement, `old_string` → `new_string`, `replace_all` |
| Codex | `apply_patch` | Unified diff/patch format (Function type) |
| Codex | `apply_patch` (freeform) | Freeform variant with Lark grammar parsing (feature flag: `ApplyPatchFreeform`) |
| Factory | `ApplyPatch` | Unified patch |
| Amp | `EditTool` (`edit_file`) | — |
| Gemini CLI | `EditTool` (`replace`) | Targeted text replacements |
| Pi (TS) | `edit` / `editTool` | Fuzzy matching fallback |
| Pi (Rust) | `edit` | `oldText` → `newText`, fuzzy fallback |
| OpenCode | `edit` | Exact string replacement |

#### A4. Notebook Edit

| Agent | Tool Name | Notes |
|-------|-----------|-------|
| Claude Code | `NotebookEdit` | `.ipynb` cell replace/insert/delete |
| Others | — | Not available |

---

### B. SEARCH & DISCOVERY

#### B1. Search File Contents (Grep)

| Agent | Tool Name | Backed By | Notes |
|-------|-----------|-----------|-------|
| Claude Code | `Grep` | `ripgrep.node` (NAPI) | Regex, glob filter, output modes, context lines |
| Codex | `file_search` | ripgrep (compiled in) | Unified search tool |
| Factory | _(via shell `rg`)_ | `rg` (downloaded separately) | No dedicated tool |
| Amp | `SearchTool` | ripgrep (downloaded separately) | `AMP_RIPGREP_PATH` |
| Gemini CLI | `GrepTool` (`grep_search`) | Built-in | Content search |
| Gemini CLI | `RipGrepTool` (`grep_search_ripgrep`) | ripgrep | Optimized fallback variant |
| Pi (TS) | `grep` / `grepTool` | shells out to `rg` | — |
| Pi (Rust) | `grep` | shells out to `rg --json` | `context`, `limit` params |
| OpenCode | `grep` | shells out to `ripgrep` | Respects `.gitignore` |

#### B2. Search File Names (Find/Glob)

| Agent | Tool Name | Backed By | Notes |
|-------|-----------|-----------|-------|
| Claude Code | `Glob` | `file-index.node` (NAPI) | Glob patterns, sorted by mtime |
| Codex | `file_search` | compiled in | Same tool as content search |
| Factory | _(via shell)_ | — | No dedicated tool |
| Amp | `ListTool` (`list_dir`) | built-in | — |
| Gemini CLI | `GlobTool` (`glob`) | built-in | Glob patterns |
| Pi (TS) | `find` / `findTool` | shells out to `fd` | — |
| Pi (Rust) | `find` | shells out to `fd --glob` | — |
| OpenCode | `glob` | built-in | Respects `.gitignore` |

#### B3. List Directory

| Agent | Tool Name | Notes |
|-------|-----------|-------|
| Claude Code | _(via `Glob`)_ | No separate ls tool |
| Codex | `list_dir` | Experimental dedicated tool |
| Factory | _(via shell)_ | No dedicated tool |
| Amp | `ListTool` | Same tool as find |
| Gemini CLI | `LSTool` (`list_directory`) | Dedicated directory listing |
| Pi (TS) | `ls` / `lsTool` | — |
| Pi (Rust) | `ls` | `limit` (default 500) |
| OpenCode | `list` | Uses ripgrep internally |

---

### C. SHELL EXECUTION

#### C1. Run Shell Command

| Agent | Tool Name | Notes |
|-------|-----------|-------|
| Claude Code | `Bash` | PTY via Bun, timeout, background mode, sandbox (seccomp Linux) |
| Codex | `shell_command` | Simple shell exec (when UnifiedExec off) |
| Codex | `exec_command` | **UnifiedExec** — full PTY-backed execution (default on non-Windows) |
| Codex | `write_stdin` | Send input to interactive PTY sessions |
| Codex | `container.exec` | Run commands inside containers |
| Factory | `execute-cli` | Can be disabled via `--disabled-tools` |
| Amp | `BashTool` | Standard shell execution |
| Gemini CLI | `ShellTool` (`run_shell_command`) | Shell execution with sandbox support |
| Pi (TS) | `bash` / `bashTool` | `!command` / `!!command` shortcuts |
| Pi (Rust) | `bash` | `timeout` (default 120s), process tree cleanup |
| OpenCode | `bash` | Runs in project environment |

#### C2. JS REPL

| Agent | Tool Name | Notes |
|-------|-----------|-------|
| Codex | `js_repl` | Persistent Node.js kernel; can call other tools via `codex.tool(name, args?)` |
| Codex | `js_repl_reset` | Clears/resets the JS REPL kernel state |
| Others | — | Not available |

---

### D. WEB & NETWORK

#### D1. Web Search

| Agent | Tool Name | Notes |
|-------|-----------|-------|
| Claude Code | `WebSearch` | Built-in, search results with URLs |
| Codex | `web_search` | Configurable: Cached, Live, or Disabled |
| Factory | _(implied)_ | — |
| Amp | _(implied)_ | — |
| Gemini CLI | `WebSearchTool` (`google_web_search`) | Google web search |
| Pi (TS) | — | Not available |
| Pi (Rust) | — | Not available |
| OpenCode | `websearch` | Via Exa AI (MCP) |

#### D2. Web Fetch

| Agent | Tool Name | Notes |
|-------|-----------|-------|
| Claude Code | `WebFetch` | Fetch URL, convert HTML→markdown, process with AI |
| Gemini CLI | `WebFetchTool` (`web_fetch`) | Fetch content from URL |
| Others | — | Not available as dedicated tool |

---

### E. USER INTERACTION

#### E1. Ask User / Confirmation

| Agent | Tool Name | Notes |
|-------|-----------|-------|
| Claude Code | `AskUserQuestion` | Structured questions with options, multi-select, previews |
| Codex | `request_user_input` | Requires `CollaborationModes` feature flag |
| Factory | _(autonomy system)_ | Auto-approve by level |
| Amp | _(permission prompt)_ | Inline prompt |
| Gemini CLI | `AskUserTool` (`ask_user`) | Prompt user for input |
| Pi (TS) | `ctx.ui.confirm()` / `ctx.ui.input()` | Via extension API |
| Pi (Rust) | _(TUI prompt)_ | Via interactive TUI |
| OpenCode | `question` | LLM asks user questions |

---

### F. PLANNING & TASK MANAGEMENT

#### F1. Plan Mode

| Agent | Tool Name | Notes |
|-------|-----------|-------|
| Claude Code | `EnterPlanMode` / `ExitPlanMode` | Read-only exploration, then present plan for approval |
| Codex | `update_plan` | Checklist with pending/in_progress/completed status |
| Codex | `/plan` | Switches to Plan collaboration mode (requires `CollaborationModes`) |
| Factory | — | Not available |
| Amp | — | Not available |
| Gemini CLI | `EnterPlanModeTool` / `ExitPlanModeTool` | Experimental (requires `experimental.plan` setting) |
| Pi (TS) | — | Not available |
| Pi (Rust) | — | Not available |
| OpenCode | _(Plan mode)_ | Disables changes, suggests implementation |

#### F2. Task Tracking

| Agent | Tool Name | Notes |
|-------|-----------|-------|
| Claude Code | `TaskCreate` / `TaskUpdate` / `TaskGet` / `TaskList` / `TaskStop` | Full task lifecycle with dependencies, owners, activeForm spinners |
| Claude Code | `TodoWrite` | Legacy todo list |
| Codex | `update_plan` | Plan items with status tracking |
| Gemini CLI | `WriteTodosTool` (`write_todos`) | Write/manage a todo list |
| Others | — | Not available as tools |

---

### G. SUB-AGENTS & MULTI-AGENT

#### G1. Spawn Sub-Agent

| Agent | Tool Name | Notes |
|-------|-----------|-------|
| Claude Code | `Task` | Typed subagents: `Bash`, `Explore`, `Plan`, `general-purpose`, `claude-code-guide`, etc. Model per type. |
| Codex | `spawn_agent` | Scoped task, returns agent ID. Part of `Collab` feature. |
| Codex | `send_input` | Send message to existing agent; supports `interrupt=true` |
| Codex | `resume_agent` | Resume previously closed agent by ID |
| Codex | `wait` | Wait for agent(s) to reach final status (with timeout) |
| Codex | `close_agent` | Shutdown agent, returns last status |
| Factory | _(orchestrator/worker)_ | Decompose into orchestrator + workers |
| Amp | `dtw-create` | Distributed task workers (remote threads) |
| Gemini CLI | Sub-agents via `.gemini/agents/*.md` | YAML frontmatter + Markdown body = system prompt. Experimental. Agents run in **YOLO mode**. |
| Pi (TS) | — | Explicitly "No Sub-agents" |
| Pi (Rust) | — | Not available |
| OpenCode | — | Not available |

---

### H. DATA & STORAGE

#### H1. SQLite

| Agent | Tool Name | Notes |
|-------|-----------|-------|
| Codex | `sqlite` | Direct database queries without shell |
| Others | — | Not available |

#### H2. Memory / Learning

| Agent | Tool Name | Storage | Notes |
|-------|-----------|---------|-------|
| Claude Code | _(auto-memory)_ | `MEMORY.md` in `~/.claude/projects/` | Writes automatically; persists across sessions; hot-reloaded |
| Codex | `memory_tool` (feature flag) | `~/.codex/memories/` | Two-phase pipeline: extraction then consolidation. `memory_summary.md`, `MEMORY.md`, `raw_memories.md`, rollout summaries, skills |
| Gemini CLI | `MemoryTool` (`save_memory`) | `~/.gemini/GEMINI.md` | Appends to `## Gemini Added Memories` section; user confirmation before save; hierarchical discovery |
| Others | — | — | Not available |

#### H3. Internal Documentation

| Agent | Tool Name | Notes |
|-------|-----------|-------|
| Gemini CLI | `GetInternalDocsTool` (`get_internal_docs`) | Retrieve internal project documentation |
| Others | — | Not available |

---

### I. IMAGE & MEDIA

#### I1. Image Processing

| Agent | Tool Name | Notes |
|-------|-----------|-------|
| Claude Code | _(native)_ | `image-processor.node` + `color-diff.node` (NAPI), `resvg.wasm` |
| Codex | `view_image` | View/analyze images |
| Pi (TS) | `read` | `read` tool supports images |
| Pi (Rust) | `read` | `read` tool supports images |
| OpenCode | _(drag & drop)_ | Drag images into terminal for context |
| Others | — | Not available |

---

### J. GIT

#### J1. Git Commit

| Agent | Tool Name | Notes |
|-------|-----------|-------|
| Codex | `codex_git_commit` | Dedicated git commit tool |
| Others | _(via shell)_ | All can `git commit` via their shell tool |

---

### K. MCP & EXTENSIONS

#### K1. MCP Tools

| Agent | Tool Name | Notes |
|-------|-----------|-------|
| Claude Code | `ListMcpResourcesTool` / `ReadMcpResourceTool` | List/read MCP resources |
| Claude Code | `ToolSearch` (MCPSearch) | Search/load deferred MCP tools (triggered when descriptions exceed 10% of context) |
| Codex | `list_mcp_resources` / `list_mcp_resource_templates` / `read_mcp_resource` | Full MCP client + embedded `codex_mcp_server` |
| Factory | _(full MCP client)_ | Per-tool enable/disable within MCP servers |
| Amp | _(full MCP client)_ | Auto-detect stdio/HTTP transport |
| Gemini CLI | `DiscoveredMCPTool` | MCP client; stdio, SSE, and **Streamable HTTP** transports; namespaced `{server}__{tool}` |
| Pi (TS) | — | **Explicitly "No MCP"** |
| Pi (Rust) | — | MCP planned |
| OpenCode | _(full MCP client)_ | Configure in `opencode.json` |

#### K2. Skills / Extensibility

| Agent | Tool Name | Notes |
|-------|-----------|-------|
| Claude Code | `Skill` | Unified skills + slash commands (since v2.1.3); 2% context budget; hot-reload; `SKILL.md` frontmatter |
| Gemini CLI | `ActivateSkillTool` (`activate_skill`) | Activate an agent skill |
| Pi (TS) | `/skill:name` | Agent Skills standard, `SKILL.md` files |
| Codex | `/skills` | GitHub-hosted skills at `openai/skills`; also in `~/.codex/memories/skills/` |
| Others | — | Not available as tool |

#### K3. Extension / Plugin Architecture

| Agent | Mechanism | Notes |
|-------|-----------|-------|
| Claude Code | Plugins (`marketplace.json`) | Commands, agents, hooks, skills, MCP servers; hot-reload; auto-update; `/plugin install/enable/disable/validate` |
| Gemini CLI | Extensions (`gemini-extension.json`) | MCP servers, prompts, commands, themes, hooks, sub-agents, skills; Git/GitHub/local sources; `gemini extensions install/update/link/enable/disable/uninstall` |
| Pi (TS) | `pi.registerTool()`, `pi.registerCommand()` | Full TypeScript extension API: tools, commands, events, UI, themes |
| Pi (Rust) | `Tool` trait (recompile) | No plugin system — implement trait and rebuild |
| Codex | `AGENTS.md` + `/skills` | Markdown-based agent instructions + curated skills |
| OpenCode | ACP (Agent Client Protocol) | JSON-RPC over stdio |
| Factory | `.factory/droids` | YAML config files defining agent behaviors |
| Amp | — | MCP only |

#### K4. Command-Based Tool Discovery

| Agent | Mechanism | Notes |
|-------|-----------|-------|
| Gemini CLI | `tools.discoveryCommand` | Shell command outputs JSON `FunctionDeclaration[]`; registered as `DiscoveredTool` |
| Others | — | Not available |

---

### L. SESSION MANAGEMENT (Commands, not LLM tools)

| Function | Claude Code | Codex | Factory | Amp | Gemini CLI | Pi (TS) | Pi (Rust) | OpenCode |
|----------|------------|-------|---------|-----|------------|---------|-----------|----------|
| **Continue** | auto-resume | yes | yes | resume thread | `--resume latest` | `/continue`, `-c` | yes | yes |
| **Resume picker** | `/resume` | `/resume` | yes | yes | `/resume` (interactive browser) | `/resume`, `-r` | yes | yes |
| **Branch/Fork** | no | `/fork` | no | thread fork | no | `/tree`, `/fork` | `create_branch_from()` | no |
| **Compact** | auto (98%) | `/compact` | no | no | `/compress` | `/compact [prompt]` | auto | no |
| **Export** | no | no | no | no | `/chat share` | `/export`, `/share` (HTML) | no | no |
| **Model switch** | `/model` | `/model` | via settings | via settings | `/model` (Auto/Manual) | `/model`, Ctrl+P | yes | via settings |
| **Rewind** | no | no | no | no | `/rewind` (navigate backward, revert state) | `/tree` (navigate any point) | yes (tree nav) | no |
| **Session cleanup** | no | no | no | no | `sessionCleanup` (maxAge, maxCount) | no | no | no |

---

### TOOL COUNT SUMMARY

| Agent | Named Tools | Via Shell | Via MCP | Via Extensions | Total Capability |
|-------|------------|-----------|---------|---------------|-----------------|
| **Claude Code** | **24+** | — | unlimited | plugins + skills | Highest built-in |
| **Codex** | **~20** | — | unlimited (+ server) | AGENTS.md + skills | Most collab tools |
| **Gemini CLI** | **~19** | — | unlimited | extensions + discovery | Richest sandbox |
| **Factory** | **~5** | fallback | unlimited | droid configs | Leanest |
| **Amp** | **~6** | fallback | unlimited | — | Balanced |
| **Pi (TS)** | **7** | fallback | **no MCP** | **unlimited** (registerTool) | Most extensible |
| **Pi (Rust)** | **7** | fallback | planned | planned (WASM) | Fastest |
| **OpenCode** | **~8** | fallback | unlimited | ACP | Most providers |

---

## 3. LLM Provider Support

| Provider | Claude Code | Codex | Factory | Amp | Gemini CLI | Pi (TS) | Pi (Rust) | OpenCode |
|----------|------------|-------|---------|-----|------------|---------|-----------|----------|
| **Anthropic** | **Primary** | — | Proxy | Direct | — | Direct | Direct | Direct |
| **OpenAI** | — | **Primary** | Proxy | Direct | — | Direct | Direct | Direct |
| **Google Gemini** | Vertex | — | Proxy | Direct | **Primary** | Direct | Direct | Direct |
| **Google Vertex AI** | Yes | — | — | — | Yes (auth) | Direct | — | Direct |
| **Azure OpenAI** | — | — | — | — | — | Direct | Direct | Direct |
| **AWS Bedrock** | Yes | — | — | — | — | Direct | — | Direct |
| **Cerebras** | — | — | — | Direct | — | Direct | — | Via Models.dev |
| **xAI (Grok)** | — | — | — | Direct | — | Direct | — | Via Models.dev |
| **Groq** | — | — | — | — | — | Direct | — | Via Models.dev |
| **Mistral** | — | — | — | — | — | Direct | — | Via Models.dev |
| **OpenRouter** | — | — | — | — | — | Direct | — | Via Models.dev |
| **Ollama/local** | — | — | — | — | — | Direct | — | Direct |
| **Any OpenAI-compat** | — | — | — | — | — | Direct | — | Via Models.dev |
| **Provider count** | 3 | 1 | ~6 (proxy) | ~5 | **1** | **15+** | 4 | **75+** |

### API Routing Pattern

| Pattern | Tools |
|---------|-------|
| **Single vendor, direct** | Claude Code (Anthropic), Codex (OpenAI), **Gemini CLI (Google)** |
| **Multi-vendor, proxied** | Factory (all through `api.factory.ai`) |
| **Multi-vendor, direct** | Amp, Pi TS, Pi Rust, OpenCode |
| **Any-compatible** | Pi TS (OpenAI-compat catch-all), OpenCode (Models.dev registry) |

### Model Routing

| Agent | Routing | Notes |
|-------|---------|-------|
| Gemini CLI | `ModelRouterService` + `ModelAvailabilityService` | Auto-fallback on failure; silent fallback for utility calls (flash-lite → flash → pro); primary agent prompts before switching |
| Codex | Single provider | Model + reasoning effort selectable via `/model` |
| Claude Code | Model per subagent type | Haiku, Sonnet, Opus selectable per Task agent |
| Others | User-configured | — |

---

## 4. Sandbox / Security

| Level | Tool | Mechanism |
|-------|------|-----------|
| **Full OS sandbox** | Codex | Landlock + seccomp + bwrap (Linux), `sandbox-exec` (macOS), restricted token (Windows) |
| **Full OS sandbox** | **Gemini CLI** | **`sandbox-exec` / Seatbelt (macOS)** + **Docker/Podman containers**; profiles: `permissive-open`, `strict-open`, `restrictive-open`, `*-proxied`; custom Dockerfiles; network isolation |
| **Process sandbox** | Claude Code | seccomp filter (Linux only, `@anthropic-ai/sandbox-runtime`) |
| **Planned WASM sandbox** | Pi Rust | Extensions via WASM Components + capability-gated hostcalls |
| **Memory safety** | Codex, Pi Rust | `#![forbid(unsafe_code)]` (Pi Rust), compiled Rust (Codex) |
| **No sandbox (UX-only permissions)** | Factory, Amp, Pi TS, OpenCode | Permission prompts but no isolation |
| **Docker recommended** | Pi TS, OpenCode | User runs container manually |

### Permission / Approval Models

| Mode | Claude Code | Codex | Factory | Gemini CLI | Others |
|------|------------|-------|---------|------------|--------|
| **Allow everything** | `--dangerously-skip-permissions` | `danger-full-access` | `--auto high` | **YOLO** | `--no-tools` restrictions |
| **Auto-edit only** | — | — | — | **AUTO_EDIT** (auto-approve edit/write; prompt for shell) | — |
| **Read only** | custom `permissionMode` | `read-only` | `--auto low` | **PLAN** (experimental) | — |
| **Workspace write** | default (prompt per tool) | `workspace-write` | `--auto medium` | **DEFAULT** (prompt each tool) | default (prompt) |
| **Custom rules** | hooks (`PreToolUse`) + wildcard patterns `Bash(npm *)` | prefix rules (`["git","pull"]`) | `--enabled-tools/--disabled-tools` | `--allowed-tools` whitelist | `--tools <list>` (Pi) |

### Gemini CLI Sandbox Details

| Feature | macOS Seatbelt | Docker/Podman |
|---------|---------------|---------------|
| **Enable** | `GEMINI_SANDBOX=sandbox-exec` | `GEMINI_SANDBOX=docker\|podman` |
| **Profile selection** | `SEATBELT_PROFILE=strict-open` | `.gemini/sandbox.Dockerfile` |
| **FS isolation** | Profile-based read/write rules | Volume mounts only (project, settings, tmp) |
| **Network** | Default open; `*-proxied` routes through proxy | Isolated; optional proxy via `GEMINI_SANDBOX_PROXY_COMMAND` |
| **Custom config** | `.gemini/sandbox-macos-<profile>.sb` | `SANDBOX_MOUNTS`, `SANDBOX_ENV`, `SANDBOX_FLAGS` |
| **Entrypoint** | — | `.gemini/sandbox.bashrc` |
| **User mapping** | — | Linux: match host UID/GID |

### Environment Variable Redaction (Gemini CLI only)

Gemini CLI has a dedicated `sanitizeEnvironment()` function:
- Auto-enabled in CI (when `GITHUB_SHA` present)
- Redacts by **name pattern** (TOKEN, SECRET, PASSWORD, KEY, AUTH, CREDENTIAL, PRIVATE, CERT)
- Redacts by **value pattern** (private keys, certificates, embedded credentials, API keys: GitHub, Google, AWS, JWT, Stripe, Slack)
- Configurable allowlist/blocklist in `settings.json` under `security.environmentVariableRedaction`

---

## 5. Hook / Event Systems

| Hook Event | Claude Code | Codex | Gemini CLI | Others |
|------------|------------|-------|------------|--------|
| **Session start** | `SessionStart` → inject `additionalContext` | — | `SessionStart` → init resources, load context | — |
| **Session end** | `SessionEnd` (mentioned) | — | `SessionEnd` → cleanup, save state | — |
| **Before tool use** | `PreToolUse` → allow/deny/modify input | — | `BeforeTool` → validate args, block ops | — |
| **After tool use** | `PostToolUse` → informational | — | `AfterTool` → process results, run tests | — |
| **Before model call** | — | — | `BeforeModel` → modify prompts, swap models, mock | — |
| **After model call** | — | — | `AfterModel` → filter/redact responses | — |
| **User prompt submit** | `UserPromptSubmit` → inject context | — | `BeforeAgent` → add context, validate, block | — |
| **Agent completion** | `Stop` → return decision | — | `AfterAgent` → review output, force retry | — |
| **Permission request** | `PermissionRequest` → auto_approve/deny | — | — (handled by approval modes) | — |
| **Before compaction** | `PreCompact` | — | `PreCompress` → save state | — |
| **Notification** | `Notification` | — | `Notification` → desktop alerts | — |
| **Setup** | `Setup` (via `--init`) | — | — | — |
| **Sub-agent start** | `SubagentStart` → modify config | — | — | — |
| **Sub-agent stop** | `SubagentStop` → informational | — | — | — |
| **Teammate idle** | `TeammateIdle` | — | — | — |
| **Task completed** | `TaskCompleted` | — | — | — |
| **Before tool selection** | — | — | `BeforeToolSelection` → filter/optimize | — |
| **Hook count** | **14** | **0** | **11** | 0 |

### Hook Communication

| Aspect | Claude Code | Gemini CLI |
|--------|------------|------------|
| **Input** | JSON via `stdin` | JSON via `stdin` (includes `session_id`, `transcript_path`, `cwd`, `hook_event_name`, `timestamp`; tool hooks add `tool_name`, `tool_input`, `tool_response`) |
| **Output** | JSON via `stdout` | JSON via `stdout` (`systemMessage`, `suppressOutput`, `continue`, `stopReason`, `decision`, `reason`) |
| **Exit codes** | `0`=success, `1`=error, `2`=block | `0`=success, `2`=system block, other=warning |
| **Timeout** | 10 minutes (configurable: `CLAUDE_CODE_HOOK_TIMEOUT`) | Configurable per-hook (`timeout` field in ms) |
| **Config location** | `hooks.json` in plugins; skill/agent frontmatter; `settings.json` | `settings.json` under `hooks` key; extension manifests |

---

## 6. Memory Systems Comparison

| Aspect | Claude Code | Codex | Gemini CLI |
|--------|------------|-------|------------|
| **File** | `MEMORY.md` | `memory_summary.md` + `MEMORY.md` + rollout summaries + skills | `GEMINI.md` |
| **Location** | `~/.claude/projects/<hash>/memory/` | `~/.codex/memories/` | `~/.gemini/GEMINI.md` (global) + project-level |
| **How saved** | Auto-written by agent | Two-phase pipeline: extraction (Spark model) → consolidation (full model) | `save_memory` tool with user confirmation + diff |
| **Loaded into prompt** | Always (first 200 lines of MEMORY.md) | `memory_summary.md` injected into developer instructions | Hierarchical: global → ancestors → project → subdirectories |
| **Hierarchical** | Project-level only | Global only | **Yes** — global + ancestor dirs + project + subdirs |
| **Import syntax** | — | — | `@path/to/file.md` (relative or absolute) |
| **User-editable** | `/memory` command | `/debug-m-drop`, `/debug-m-update` | `/memory add\|list\|refresh\|show` |
| **Config** | `CLAUDE_CODE_DISABLE_AUTO_MEMORY` | `MemoriesToml` settings (max ages, counts, models) | `context.fileName`, `context.importFormat`, `context.discoveryMaxDirs` |

---

## 7. Slash Commands Comparison

### Command Categories

| Category | Claude Code | Codex | Gemini CLI |
|----------|------------|-------|------------|
| **New/Clear** | `/clear` | `/new` | `/clear` |
| **Resume** | `/resume` (fork support) | `/resume`, `/fork` | `/resume` (interactive browser), `/chat resume <tag>` |
| **Compact** | `/compact` | `/compact` | `/compress` |
| **Model** | `/model` | `/model` | `/model` |
| **Permissions** | `/permissions` | `/permissions` (alias `/approvals`) | `/policies` |
| **Settings** | `/config` (alias `/settings`) | — | `/settings` |
| **Status** | `/stats`, `/usage` | `/status` | `/stats` |
| **Help** | `/help` | — | `/help` (alias `/?`) |
| **Plugin/Ext** | `/plugin install/enable/disable/marketplace/validate` | `/skills`, `/apps` | `/extensions`, `/commands`, `/hooks` |
| **MCP** | `/mcp enable/disable` | `/mcp` | — |
| **Memory** | `/memory` | `/debug-m-drop`, `/debug-m-update` | `/memory add/list/refresh/show` |
| **Plan** | `/plan` | `/plan` (requires feature) | — (Plan is an approval mode) |
| **Review** | `/pr-review-toolkit:review-pr` | `/review` | — |
| **Git** | — | `/diff` | — |
| **Vim** | `/vim` | — | `/vim` |
| **Fast mode** | `/fast` | — | — |
| **Theme** | `/theme` | `/personality` | `/theme` |
| **Background** | `/tasks` | `/ps`, `/clean` | — |
| **Exit** | — | `/exit` (alias `/quit`) | `/quit` (alias `/exit`) |
| **Init** | `/init` | `/init` (creates AGENTS.md) | `/init` (generates GEMINI.md) |
| **Debug** | `/doctor`, `/debug` | `/debug-config`, `/rollout`, `/experimental` | `/about`, `/shortcuts` |
| **Rewind** | — | — | `/rewind` |
| **Chat save** | — | — | `/chat save/resume/list/delete/share` |
| **Directory** | — | — | `/directory add/show` |
| **Auth** | `/login`, `/logout` | `/logout` | `/auth` |
| **Collab** | — | `/collab`, `/agent` | — |
| **Teleport** | `/teleport` | — | — |
| **Approx count** | **~30** | **~35** | **~30** |

---

## 8. Multi-Agent / Collaboration

| Feature | Claude Code | Codex | Gemini CLI | Others |
|---------|------------|-------|------------|--------|
| **Sub-agents** | `Task` tool (Bash, Explore, Plan, general-purpose, etc.) | `spawn_agent`, `send_input`, `resume_agent`, `wait`, `close_agent` | `.gemini/agents/*.md` (experimental, YOLO mode) | Factory: orchestrator/worker; Amp: DTW |
| **Agent communication** | Background agents send wake messages to main | `send_input` with `interrupt` flag; queued messages | A2A server (`message/stream` protocol) | — |
| **Agent lifecycle** | TaskManager: create, notify, terminate | `pendingInit` → `running` → `completed/errored/shutdown` | Defined by YAML frontmatter (`max_turns`, `timeout_mins`) | — |
| **Background execution** | **Ctrl+B** to background; auto-background long commands | `/ps` list, `/clean` stop all | — | — |
| **Cloud tasks** | — | `codex cloud exec/list/status/diff/apply` (remote execution, TUI) | — | — |
| **A2A server** | — | — | **Experimental A2A HTTP server** (Linux Foundation standard; `development-tool` extension) | — |
| **ACP support** | — | — | `--experimental-acp` (Zed editor integration, `AcpFileSystemService`) | OpenCode: JSON-RPC over stdio |
| **Collab modes** | Agent teams (`CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`) | `/collab`, `/plan` (Default, Plan, PairProgramming, Execute) | — | — |
| **API transport** | Anthropic Messages API (SSE) | Responses API (SSE) + **WebSocket** (experimental, incremental updates) | Gemini API (SSE) | — |
| **IDE protocol** | — | JSON-RPC 2.0 over stdio (`codex-app-server`) | ACP via `zedIntegration.ts` | — |

---

## 9. Feature Flags (Codex-specific)

Codex has a comprehensive feature flag system. All flags in `codex-rs/core/src/features.rs`:

| Flag | Key | Stage | Default | Controls |
|------|-----|-------|---------|----------|
| `ShellTool` | `shell_tool` | Stable | true | Default shell execution |
| `UnifiedExec` | `unified_exec` | Stable | true (non-Win) | PTY-backed `exec_command` + `write_stdin` |
| `GhostCommit` | `undo` | Stable | false | Ghost commit per turn for undo |
| `ApplyPatchFreeform` | `apply_patch_freeform` | UnderDev | false | Freeform patch with Lark grammar |
| `JsRepl` | `js_repl` | UnderDev | false | JavaScript REPL tools |
| `JsReplToolsOnly` | `js_repl_tools_only` | UnderDev | false | Restrict to JS REPL only |
| `MemoryTool` | `memory_tool` | UnderDev | false | Memory extraction + consolidation |
| `Collab` | `collab` | Experimental | false | Sub-agent tools (spawn/send/resume/wait/close) |
| `RequestRule` | `request_rule` | Experimental | false | Model proposes exec rules |
| `Apps` | `apps` | Experimental | false | ChatGPT App (Connector) integration |
| `UseLinuxSandboxBwrap` | `use_linux_sandbox_bwrap` | Experimental | false | Bubblewrap sandbox pipeline |
| `CollaborationModes` | *(implied)* | *(implied)* | false | `/plan`, `/collab`, `request_user_input` |

Toggle via: `codex features enable/disable <name>` or `config.toml` under `[features]`.

---

## 10. Session & Context Management

| Feature | Claude Code | Codex | Factory | Amp | Gemini CLI | Pi (TS) | Pi (Rust) | OpenCode |
|---------|------------|-------|---------|-----|------------|---------|-----------|----------|
| **Storage** | Internal | SQLite + JSONL | Internal | Threads (cloud) | JSON in `~/.gemini/tmp/<hash>/chats/` | JSONL tree | JSONL tree | KV store + sessions |
| **Branching** | No | `/fork` | No | Thread fork | No | **Yes** (`/tree`, `/fork`) | **Yes** (tree nav) | No |
| **Compaction** | Auto (98%) + `/compact` | `/compact` | No | No | `/compress` | `/compact` | Auto | No |
| **Resume** | Auto-continue + `/resume` | `/resume` picker + by ID | Yes | Resume thread | `--resume` (latest/index/UUID) + `/resume` browser | `/resume`, `/continue` | Yes | Yes |
| **Rewind** | No | No | No | No | `/rewind` (navigate backward, revert) | `/tree` (navigate any point) | Yes | No |
| **Export** | No | No | No | No | `/chat share` | `/export`, `/share` (HTML) | No | No |
| **Cleanup** | No | No | No | No | `sessionCleanup` (maxAge, maxCount, minRetention) | No | No | No |
| **Context window** | Auto-compact at 98% | Truncation | Unknown | Unknown | Configurable `maxSessionTurns` | Compact + truncation | Smart truncation (head/tail) | Unknown |

---

## 11. Extension / Plugin Architecture

| Approach | Tool | Mechanism |
|----------|------|-----------|
| **Plugins** (commands, agents, hooks, skills, MCP) | Claude Code | `marketplace.json` registry; `.claude-plugin/plugin.json`; hot-reload; auto-update; trust warnings |
| **Extensions** (MCP, prompts, commands, themes, hooks, agents, skills) | Gemini CLI | `gemini-extension.json` manifest; Git/GitHub/local sources; `gemini extensions install/link/update/enable/disable/uninstall` |
| **TypeScript extensions** | Pi TS | `pi.registerTool()`, `pi.registerCommand()`, event hooks, UI components |
| **Pi Packages** | Pi TS | Extensions + skills + prompts + themes in one installable package |
| **Skills** (Agent Skills standard) | Pi TS, Claude Code, Gemini CLI, Codex | Markdown files with instructions the agent reads on demand |
| **MCP servers** | Claude Code, Codex, Factory, Amp, Gemini CLI, OpenCode | External process providing tools via MCP protocol |
| **Hooks** (shell commands on events) | Claude Code (14 events), Gemini CLI (11 events) | Shell scripts triggered on tool/lifecycle events; JSON I/O |
| **WASM + QuickJS** (planned) | Pi Rust | Sandboxed extensions with capability-gated hostcalls |
| **ACP** (Agent Client Protocol) | OpenCode, Gemini CLI | JSON-RPC over stdio for agent-client integration |
| **A2A** (Agent-to-Agent) | Gemini CLI | HTTP server for multi-agent coordination (experimental) |
| **Droid configs** | Factory | `.factory/droids` YAML files defining agent behaviors |
| **AGENTS.md** | Codex | Markdown-based agent instructions per repo |
| **Tool discovery command** | Gemini CLI | Shell command → JSON `FunctionDeclaration[]` → auto-registered tools |

---

## 12. Telemetry

| | Claude Code | Codex | Factory | Amp | Gemini CLI | Pi (TS) | Pi (Rust) | OpenCode |
|--|------------|-------|---------|-----|------------|---------|-----------|----------|
| **Analytics** | Segment | Statsig | Segment | — | **Clearcut** (Google) | **None** | **None** | **None** |
| **Error tracking** | Sentry (ref) | — | Sentry | Sentry | — | **None** | **None** | **None** |
| **APM/Logs** | Datadog | OTLP | Datadog + OTel | OTel + Prometheus | **OpenTelemetry** (GCP, OTLP, File exporters) | **None** | **None** | **None** |
| **Feature flags** | GrowthBook | Statsig | — | — | — | **None** | **None** | **None** |
| **Default state** | On | On | On | On | **Off** | **Off** | **Off** | **Off** |
| **Opt-out** | Yes | Yes | Yes | Yes | **Opt-in** (`telemetry.enabled`) | N/A | N/A | N/A |
| **Phones home** | Yes | Yes | Yes | Yes | **Only if opted in** | **No** | **No** | **No** |

Gemini CLI is notable for being the first **commercial tool** to default telemetry to OFF (opt-in only).

### Gemini CLI Telemetry Events (when enabled)
`config`, `user_prompt`, `tool_call`, `api_request`, `api_response`, `api_error`, `approval_mode_switch`, `approval_mode_duration`, `tool_output_truncated`, `edit_strategy`, `edit_correction`, `file_operation`, `malformed_json_response`, `slash_command`, `model_routing`, `flash_fallback`, `ripgrep_fallback`, `extension_install/uninstall/enable/disable/update`, `agent.start/finish`, `ide_connection`

---

## 13. What's Actually The Same (Semantic Core)

Every single one of these 8 tools does the same thing at its core:

1. **Read a system prompt** (from embedded config + repo-level file)
2. **Stream an LLM response** (SSE from an API)
3. **Parse tool calls** from the response
4. **Execute tools** (shell commands, file read/write/edit, search)
5. **Feed results back** to the LLM
6. **Loop** until the task is done
7. **Ask permission** before dangerous operations

The differences are:
- **How many tools** (5–24)
- **How they're named** (cosmetic)
- **What runtime** runs the loop (Bun JS, Rust, Node.js)
- **Which LLMs** they talk to (1 to 75+)
- **How much they sandbox** tool execution (none to full OS isolation)
- **How extensible** they are beyond built-in tools
- **Whether they phone home** (and if opt-in vs opt-out)
- **How rich their hook/event system is** (0 to 14 events)
- **Memory persistence** (none, auto-write, two-phase pipeline, user-confirmed)

---

## 14. Actual Differentiators (Not Just Naming)

### Architecture (Fundamental)

| Category | Tools | Why It Matters |
|----------|-------|---------------|
| **Rust native** | Codex, Pi Rust | ~10ms startup, <15MB binary, lowest memory, `forbid(unsafe_code)` |
| **Bun standalone** | Claude Code, Factory, Amp, OpenCode | ~56MB runtime overhead, but rapid JS development |
| **Node interpreted** | Gemini CLI, Pi TS | No binary, just `npm install`, but Node startup penalty |

### Provider Strategy (Business Model)

| Strategy | Tools | Implication |
|----------|-------|-------------|
| **Vendor-locked** | Claude Code (Anthropic), Codex (OpenAI), **Gemini CLI (Google)** | Best integration with own models, but no choice |
| **Proxy** | Factory | Provider-agnostic but adds latency + dependency on Factory's infra |
| **Direct multi-vendor** | Amp, Pi TS, Pi Rust, OpenCode | User picks any model, no middleman |

### Security (Trust Model)

| Level | Tools | What You Get |
|-------|-------|-------------|
| **Full OS sandbox** | Codex, **Gemini CLI** | Real sandboxing — agent can't escape workspace |
| **Process filtering** | Claude Code | seccomp on Linux, nothing on macOS |
| **Planned WASM isolation** | Pi Rust | Extensions sandboxed, not yet implemented |
| **Trust the user** | Factory, Amp, Pi TS, OpenCode | Permission prompts only, no real isolation |

### Extensibility (Power User)

| Level | Tools | What You Can Do |
|-------|-------|----------------|
| **Full extension API** | Pi TS | Register tools, commands, events, UI components, themes |
| **Plugins + Hooks + Skills + MCP** | Claude Code (14 hook events) | Shell hooks on events + marketplace plugins + skills + MCP |
| **Extensions + Hooks + MCP + A2A** | Gemini CLI (11 hook events) | Extension manifests + hook system + MCP + A2A + tool discovery commands |
| **MCP + Skills** | Codex | MCP client/server + curated skills + AGENTS.md |
| **MCP only** | Factory, Amp, OpenCode | Add tools via external MCP servers |
| **Fork the code** | Pi Rust | No plugin system — implement `Tool` trait and recompile |

### Performance (Cold Start)

| Tier | Tools | Startup |
|------|-------|---------|
| **<15ms** | Pi Rust | Custom Rust binary, measured 11-13ms |
| **~100ms** | Codex | Rust binary (larger due to embedded features) |
| **~300-500ms** | Claude Code, Factory, Amp, OpenCode | Bun runtime initialization |
| **~1-2s** | Gemini CLI, Pi TS | Node.js startup + module resolution |

### Unique Innovations

| Innovation | Tool | No Other Tool Has This |
|-----------|------|----------------------|
| Embedded MCP server | Codex | Other tools call INTO it, not just out |
| Full collab tool suite (spawn/send/resume/wait/close) | Codex | Complete sub-agent lifecycle management as tools |
| Cloud tasks (remote execution + apply) | Codex | Submit tasks to cloud, apply diffs locally |
| WebSocket transport for API | Codex | Incremental updates, not full re-send |
| JS REPL tool (call other tools from JS) | Codex | `codex.tool(name, args?)` from JavaScript |
| 14 hook events + `PermissionRequest` auto-approve | Claude Code | Most comprehensive hook system |
| Plugin marketplace with auto-update | Claude Code | Hot-reload + trust warnings + auto-update |
| Auto-memory (`MEMORY.md`) | Claude Code | Learns patterns across sessions autonomously |
| Background agents (Ctrl+B) | Claude Code | Background long tasks, auto-background |
| Agent teams (research preview) | Claude Code | Multi-agent collaboration with `TeammateIdle`/`TaskCompleted` hooks |
| A2A HTTP server (Linux Foundation standard) | Gemini CLI | Expose agent as A2A endpoint for multi-agent coordination |
| macOS Seatbelt profiles (permissive/strict/restrictive + proxied) | Gemini CLI | Finest-grained macOS sandbox configuration |
| Environment variable redaction | Gemini CLI | Pattern-based redaction of secrets in env vars |
| Telemetry off by default (opt-in) | Gemini CLI | First commercial tool to default telemetry OFF |
| Tool discovery command | Gemini CLI | Shell command → auto-registered tools without MCP |
| ReadManyFilesTool (batch read) | Gemini CLI | Read multiple files in one tool call |
| WASM+QuickJS extension sandbox | Pi Rust (planned) | Extensions sandboxed without OS-level isolation |
| Tree-structured session branching | Pi TS, Pi Rust | Navigate/fork any point in conversation history |
| Thinking levels (off→xhigh) | Pi TS, Pi Rust | Fine-grained control over reasoning depth |
| 75+ providers via Models.dev | OpenCode | Plug in almost any LLM without code changes |
| Tauri desktop + TUI + server | OpenCode | Three UIs from one codebase |
| Distributed task workers | Amp (`dtw-create`) | Fan out work to remote execution threads |
| LLM proxy routing | Factory | Swap providers server-side without client changes |
| Agent Skills standard | Pi TS | Open spec for portable skill packages |
| Agent Client Protocol (ACP) | OpenCode, Gemini CLI | Standardized agent↔client protocol |
| Session rewind with state revert | Gemini CLI | `/rewind` navigates backward AND reverts file state |

---

## 15. TL;DR — If You Want...

| If You Want... | Use |
|----------------|-----|
| Maximum security/sandboxing | **Codex** (Landlock+seccomp+bwrap) or **Gemini CLI** (Seatbelt+Docker) |
| Most tools out of the box (24+) | **Claude Code** |
| Custom tool/extension development | **Pi TS** (full API) or **Gemini CLI** (extensions + tool discovery) |
| Fastest startup (<15ms) + smallest binary | **Pi Rust** |
| Use any LLM provider | **OpenCode** (75+) or **Pi TS** (15+) |
| Enterprise proxy routing | **Factory** |
| No telemetry / fully open source | **Pi TS**, **Pi Rust**, or **OpenCode** |
| Telemetry opt-in (commercial but privacy-respecting) | **Gemini CLI** |
| Session branching & conversation trees | **Pi TS** or **Pi Rust** |
| Desktop GUI (not just terminal) | **Codex** (Electron) or **OpenCode** (Tauri) |
| Multi-agent collaboration | **Codex** (collab tools) or **Claude Code** (agent teams) |
| Cloud/remote task execution | **Codex** (cloud tasks) |
| Rich hook/event system | **Claude Code** (14 events) or **Gemini CLI** (11 events) |
| A2A multi-agent protocol | **Gemini CLI** |
| Memory that persists across sessions | **Claude Code** (auto), **Codex** (two-phase pipeline), or **Gemini CLI** (save_memory) |
| Multi-provider without a proxy | **Amp** or **Pi TS** |
