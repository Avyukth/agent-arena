# The Anatomy of Coding-Agent Harnesses

**A comparative dissection of eight bodies — 2026-08-24**

---

## 1. The Anatomy Framing

A coding agent is a symbiosis of two organisms: the **model is the brain**, and the **harness is the body** the brain lives in. The brain does the reasoning, but every act of perception and manipulation runs through the body's organs — the **skeleton** (code structure and packaging), the **heart** (the agent loop that pumps turns), the **lungs** (context management, the breath of tokens), the **liver** (detoxifying tool output: truncation, spilling, redaction), the **hands** (the tool suite), the **digestive system** (ingesting files, repos, and the web), the **nervous system** (events and hooks), the **immune system** (permissions and sandboxing), **memory** (session persistence and learning), the **reproductive system** (subagents and swarms), the **endocrine system** (configuration and provider abstraction), the **skin** (UI surfaces), and the **DNA** (extensibility: plugins, skills, MCP, SDKs).

Dissecting eight harnesses organ-by-organ reveals that the field has not converged on one body plan. There are heavyweight omnivores with every organ oversized, armored draft horses that eat only through their hands, octopi with almost no skeleton whose organs are detachable plugins, and whales that live in messaging apps and grow their own skills. The same organ — say, the lungs — has evolved at least five distinct compaction mechanisms across these bodies. What follows is the grade matrix, then a system-by-system comparison.

**The eight body types** (each harness's one-line identity, from its dissection):

- **Claude Code** — "the apex omnivore: a heavyweight body with every organ present and most of them oversized — richest tool suite, deepest hook system, and a context-breathing apparatus no rival matches"
- **OpenAI Codex CLI** — "a draft horse in body armor: massive native musculature, triple-redundant immune system, and a surprisingly small mouth — it eats through its hands (the shell), not through built-in senses"
- **DeepSeek Harness (dsh)** — "an octopus: almost no rigid skeleton — a typed nervous system (Cordis) wearing ~230 detachable plugin-organs, where even the heart and hands are limbs that regrow from config"
- **Hermes Agent** — "a blue whale with a hive of symbiotes: an enormous Python organism that lives in your messaging apps, grows its own skills, and carries seven interchangeable terminal stomachs"
- **Kimi CLI** — "An anime-souled axolotl: a mid-sized async Python body with a genuinely unique organ — a Steins;Gate time machine (D-Mail) that lets the brain send messages back to earlier checkpoints of its own conversation."
- **Oh My Pi (omp)** — "A blue whale with opposable thumbs: a maximalist TypeScript body over a Rust in-process organ bank — enormous, omnivorous, and surprisingly fast because nothing forks."
- **OpenCode** — "a blue whale: enormous, highly organized, every organ over-developed — a 30-package Effect-TS organism where the agent loop is one small chamber of a client-server, event-sourced, multi-surface platform"
- **Pi Coding Agent** — "An octopus: small hard core, no shell, and a nervous system so distributed that most of its organs (permissions, subagents, plan mode, MCP) are grown on demand as TypeScript extensions."

---

## 2. The Grade Matrix

Grades: **absent** < **vestigial** < **basic** < **developed** < **exceptional**.

| Organ | Claude Code | Codex | dsh | Hermes | Kimi CLI | Oh My Pi | OpenCode | Pi |
|---|---|---|---|---|---|---|---|---|
| **Skeleton** | developed | **exceptional** | developed | developed | developed | **exceptional** | **exceptional** | developed |
| **Heart** | developed | developed | developed | **exceptional** | **exceptional** | **exceptional** | developed | developed |
| **Lungs** | **exceptional** | **exceptional** | developed | **exceptional** | developed | **exceptional** | **exceptional** | developed |
| **Liver** | developed | developed | developed | developed | developed | developed | developed | developed |
| **Hands** | **exceptional** | developed | developed | **exceptional** | developed | **exceptional** | **exceptional** | developed |
| **Digestive** | developed | basic | developed | developed | developed | developed | developed | basic |
| **Nervous** | **exceptional** | developed | **exceptional** | **exceptional** | developed | developed | **exceptional** | **exceptional** |
| **Immune** | developed | **exceptional** | developed | developed | basic | developed | developed | basic |
| **Memory** | **exceptional** | **exceptional** | developed | **exceptional** | developed | **exceptional** | developed | developed |
| **Reproductive** | **exceptional** | developed | **exceptional** | **exceptional** | developed | developed | developed | vestigial |
| **Endocrine** | developed | developed | developed | **exceptional** | developed | **exceptional** | **exceptional** | developed |
| **Skin** | developed | developed | developed | **exceptional** | developed | **exceptional** | **exceptional** | **exceptional** |
| **DNA** | **exceptional** | developed | **exceptional** | **exceptional** | developed | **exceptional** | **exceptional** | **exceptional** |

Notably, **no organ is absent in any body**, and only one is vestigial (Pi's reproductive system — a deliberate design stance). The liver is the great equalizer: every harness grades "developed", none exceptional. The DNA row is the most uniformly evolved organ in the field: six of eight are exceptional.

---

## 3. Organ-by-Organ Comparison

### 3.1 Skeleton — code structure and packaging

| Harness | How it works | Standout |
|---|---|---|
| Claude Code | TypeScript compiled into a single 184MB Bun standalone binary (84MB minified JS bundle); native NAPI addons (ripgrep.node, file-index.node, image-processor.node) + resvg.wasm; everything in one bundle | Ships ripgrep and a file-indexer as in-process NAPI modules — search never forks a process |
| Codex | ~135-crate Rust workspace (~1.4M LOC), Cargo + Bazel builds, native binary in npm wrapper; multi-headed: TUI, app-server JSON-RPC daemon, exec-server, MITM proxy, MCP server | Busybox-style arg0 dispatch: one hardened binary re-execs itself as apply_patch or the Linux sandbox helper |
| dsh | ~230-package TypeScript/Node pnpm monorepo on vendored Cordis; the model adapter, tool registry, and the agent loop itself are plugins mounted from YAML config rows — no privileged core | Boot-time composition from patch layers: any shipped row, including the agent loop, is replaceable by a user YAML patch |
| Hermes | Python monolith (~1.8M LOC, 4,545 files) with 20K+ line single files; TS confined to UI; uv-managed runtime installed by curl\|bash into ~/.hermes | The largest agent harness core in circulation, distributed as an installer-managed uv environment rather than a binary |
| Kimi CLI | Pure Python 3.12+ asyncio uv workspace: kimi_cli core + kosong (LLM abstraction) + kaos (async OS abstraction with local and SSH backends) | kaos: every file/shell tool runs through an async VFS/process layer that is remotable by construction (local or SSH) |
| Oh My Pi | TypeScript on Bun, ~18 packages + 7 Rust crates in one N-API addon; links ripgrep, ast-grep, PTY, and a vendored brush bash fork with ~58-67 coreutils compiled in | The "no fork-exec" doctrine: bash, ripgrep, sed, jq, fd all statically linked into the agent process |
| OpenCode | ~30-package TypeScript monorepo on Bun, built entirely on Effect-TS (typed DI via a LayerNode graph); client-server: engine exposes a typed HTTP API, every surface is a client | Effect-TS services are the skeleton itself — typed effects, scoped resources, fiber interruption for free |
| Pi | 10 npm workspaces (~146K LOC TS); extensions loaded at runtime as TypeScript via jiti, so the installed artifact stays user-modifiable; also Bun single-file binaries | Dual distribution: npm package whose extension layer executes user TS in-process, plus compiled binaries from the same tree |

**Analysis.** Codex has the strongest conventional skeleton — a 135-crate Rust workspace with an armored single binary that morphs personalities by arg0 — while OpenCode's Effect-TS service graph is the most *architecturally* rigorous. Three evolutionary strategies diverge here: monolith-in-a-binary (Claude Code, Codex), plugin-swarm with no privileged core (dsh, and Pi's runtime-loaded TS), and native-code-in-process (Oh My Pi's Rust organ bank, Claude Code's NAPI addons). Hermes takes the opposite bet from everyone: an enormous interpreted monolith whose skeleton is barely load-bearing, distributed as a managed Python environment.

### 3.2 Heart — the agent loop

| Harness | How it works | Standout |
|---|---|---|
| Claude Code | Main-loop state machine with autoCompactTracking and recovery counters; SSE streaming with x-should-retry/529 handling; Esc aborts, Enter queues messages; read-only tools dispatch in parallel | Automatic max-output-tokens recovery: a truncated turn self-heals with a "Continue from where you left off" prompt |
| Codex | SQ/EQ (submission/event queue) engine; ToolRouter with read/write-lock parallelism; queued input classified as Steer and injected without aborting; mid-turn token-limit check triggers inline compaction | Pre-warmed client sessions: the model connection opens during startup so the first turn's TTFT skips connection setup |
| dsh | Durable turn/step state machine over typed waterfalls (agent/pre-step can rewrite claimed messages, agent/turn-stopping can force continuation); retry is itself a plugin with durable scheduled retries | Runtime invariant that anything model-visible is reconstructable from the append-only session log — asserted, not aspirational |
| Hermes | 8,418-line conversation loop; error classifier → FailoverReason verdicts (retry / compress / rotate credential / fallback) with nine failover continue-paths; interrupted output re-injected as a scaffolded correction block (A/B-tested) | Pluggable transform_api_error_classification hook: provider plugins own their error quirks before the built-in failover pipeline runs |
| Kimi CLI | KimiSoul step loop (max 1000 steps/turn) with per-step checkpointing; tenacity retry + provider rotation on 401; explicit termination reasons; a "Ralph loop" re-feed mode | BackToTheFuture/D-Mail: the agent time-travels — reverts context to checkpoint N and continues with a note from "your future self" |
| Oh My Pi | ~2,900-line typed-event loop; steer/followUp queues with mid-tool interruption; layered retry with provider hints plus session-level model fallback chains; Harmony-leak recovery | TTSR: user rules pattern-match the live token stream, abort it, inject the rule as a reminder, and re-ask the model |
| OpenCode | SessionPrompt.runLoop re-reads the message log each iteration; Effect Schedule retry honoring retry-after; steering by log injection; per-step git snapshots emit patch parts | Doom-loop detection: three identical consecutive tool calls escalate to a permission ask instead of silently burning tokens |
| Pi | Two-level loop (assistant-stream → tool-batch → steering-check; outer loop drains queued follow-ups); parallel tool calls with per-tool sequential opt-out; prepareNextTurn swaps context/model between turns | A length-truncated assistant message fails every tool call in it — a guard against executing salvaged, silently incomplete JSON args |

**Analysis.** The three exceptional hearts earn it in different ways: Hermes on failover engineering (nine continue-paths, empirically A/B-tested interrupt handling), Oh My Pi on mid-stream reflexes (TTSR is the only mechanism anywhere that intervenes *during* token generation), and Kimi on the frankly unique D-Mail time machine. The divergence is between hearts that treat the loop as a resilience problem (Hermes, Codex retries) and hearts that treat it as a control-flow problem (dsh's interceptable waterfalls, Pi's steering queues). Doom-loop breakers appear independently in three bodies — OpenCode's permission escalation, Kimi's escalating reminders with force-stop at 12, and Oh My Pi's abort-reasons — suggesting convergent evolution against the same pathology.

### 3.3 Lungs — context management and compaction

| Harness | How it works | Standout |
|---|---|---|
| Claude Code | All thresholds derived arithmetically from the live model's window; two-tier: silent "microcompact" GC of old tool results + full 8-section summarization at ~93%; cache_control breakpoints tracked in session state | Dual-mode breathing: invisible microcompaction plus threshold-triggered full summarization |
| Codex | Three compaction engines: local summarization plus remote server-side compaction v1/v2 with fallback; model gets breathing tools (get_context_remaining, new_context); stable prompt_cache_key per thread | Server-side compaction: the provider compacts the thread on its side — no other major harness offloads compaction to the API |
| dsh | Token-meter vs adapter-declared window; LLM summarization of a surface region with verbatim tail, entered into the log as a durable SurfaceOp replace event; separate replay-safe tool-result pruner | Compaction is replayable history: the summary literally shadows its source nodes with recorded sourceEventSeqs |
| Hermes | Pluggable ContextEngine ABC; 8,132-line compressor with iteratively-updated structured summaries (Resolved/Pending tracking); 4 cache_control breakpoints with stable-prefix detection; also drives OpenAI's server-side native compaction | Hybrid compaction ownership: server-side native compaction clamped to fire first, local LLM summarizer armed as fallback |
| Kimi CLI | Provider usage as authoritative token count; auto-compaction at 85% or reserve breach; SimpleCompaction rebuilds history as summary + preserved tail; session id as prompt_cache_key | The /btw side-channel advertises the full toolset (then denies every call) purely to keep the prompt cache warm |
| Oh My Pi | Five-method ladder: provider-native remote → snapcompact (history as bitmap images a vision model reads back) → handoff doc → shake (drop heavy content) → soft LLM summarization; speculative pre-arming below threshold | Snapcompact: compressing text through the model's eyes instead of an LLM summarize call |
| OpenCode | Token-accounted per step-finish; mid-stream overflow cuts the stream and enqueues a hidden 'compaction' agent; budgeted tail preservation (can split a single turn); separate tool-output prune pass | Budgeted tail preservation with turn-splitting, plus pruning as a cheaper first line of defense |
| Pi | Auto-compact when tokens exceed window minus reserve; iterative summaries carrying cumulative readFiles/modifiedFiles; cache-stats computes missed tokens/dollars per turn | Cache-waste accounting: every prompt-cache miss is quantified in tokens and dollars and reported to the user |

**Analysis.** This is the most competitive organ in the field — five of eight are exceptional. Claude Code's apparatus is the most *complete* (every threshold computed from the live model, plus invisible GC), but Oh My Pi's five-method ladder is the most *diverse*, and its snapcompact — archiving history as bitmaps for a vision model to re-read — is the strangest adaptation anywhere in these dissections. The clear evolutionary split is compaction ownership: local-only summarizers (Claude Code, dsh, Kimi, OpenCode, Pi) versus bodies that delegate breathing to the provider's server with a local fallback (Codex, Hermes, Oh My Pi). Codex is alone in giving the *model* breathing tools to check its own remaining context and roll over to a fresh window.

### 3.4 Liver — detoxifying tool output

| Harness | How it works | Standout |
|---|---|---|
| Claude Code | Per-tool maxResultSizeChars caps with streaming truncation; oversized results persisted to disk with a preview stub and Read-able path; no harness-level secret redaction (delegated to permissions/sandbox) | Tool-result overflow spills to a file — detox by offloading to disk rather than amputation |
| Codex | Token-budgeted head/tail truncation; regex secret redaction + RedactedString newtype; child env excludes any variable matching \*KEY\*/\*SECRET\*/\*TOKEN\* by default; zstd rollout compression | Env-var detox at spawn time: env_clear() plus allowlist before the model's shell ever runs |
| dsh | spill-policy saves any oversized result in full to a session artifact store with a bounded preview + retrieval locator; scrubbed env for subprocesses and MCP servers; 0700/0600 file hygiene as documented bug-class rules | Spill-over-truncate: oversized output is never destroyed, and a spill failure can never convert a successful tool call into an error |
| Hermes | Vendor-prefix regex redaction at every memory/context egress boundary; centralized truncation limits; every tool error body bounded to 2,048 chars at dispatch; .env blocklist shared between file tool and terminal redactor | The .env blocklist is imported by the redactor from file_safety so the two defenses cannot drift |
| Kimi CLI | ToolResultBuilder 50K budget with explicit truncation notices; dedup organ copies duplicate-call results instead of re-executing; escalating repeat-call reminders, force-stop at 12; sensitive-file read blocklist | Three-stage escalating repeat-call reminders ending in a hard turn force-stop — a mechanical anti-doom-loop circuit breaker |
| Oh My Pi | Structured truncation metadata (expand hints) instead of silent clipping; known secrets replaced with HMAC-derived placeholders before leaving the process, deobfuscated on return; stale LSP diagnostics dropped by version counters | Round-trip secret obfuscation: providers only ever see keyed HMAC placeholders for your credentials |
| OpenCode | Truncate service spills full text to a 7-day-retention directory; head/tail preview with a hint; compaction prune pass GCs stale outputs; thin secret hygiene (Effect Redacted for server passwords) | The spill hint tells agents with the task tool to delegate inspection to the explore subagent — "do NOT read it yourself" |
| Pi | Dual-limit truncation (2000 lines / 50KB, never splitting a line); bash output ANSI-stripped and spilled to a temp file with path reported; no secret-redaction pass | Truncated bash output spills the complete transcript to a temp file, so nothing is irrecoverably lost |

**Analysis.** The only organ where nobody is exceptional and nobody is weak — the field has converged on the same two reflexes: spill-don't-amputate (Claude Code, dsh, OpenCode, Pi all persist oversized output to disk with a locator) and bounded previews. Where they diverge sharply is secret hygiene: Oh My Pi's HMAC round-trip obfuscation and Codex's spawn-time env scrubbing are proactive, Hermes redacts at every egress boundary, while Claude Code and Pi explicitly have no content-level redaction and delegate the problem to other organs. Kimi is the only one whose liver doubles as an anti-repetition circuit breaker.

### 3.5 Hands — the tool suite

| Harness | How it works | Standout |
|---|---|---|
| Claude Code | 19 unconditional + 9 gated tools (28 total); exact string-replace Edit with diff previews; Bash with PTY, background modes, sandboxing; per-tool input_examples, strict schemas, result-size caps; CLAUDE_CODE_SIMPLE collapses to Bash alone | 28 built-in tools — the largest *native* suite of the binary-shipped harnesses — with feature-gated swap-ins rather than a static list |
| Codex | Deliberately shell-first: no read/write/grep tools — exec_command (PTY-backed, session-reusing) + write_stdin + apply_patch (V4A grammar in Lark, streaming parser); 34 registered identifiers incl. collab tools | Code Mode: the model restricted to exec + wait, writing JavaScript that calls every other tool inside a sandboxed V8 isolate |
| dsh | 59 model-visible tools across tool-\* packages, with a CI-verified generated catalog; string-replace edit gated by a read-before-write policy plugin; shell as a seam (one-shot, PTY, jobs); glob/grep via bundled ripgrep | Code mode collapses the whole suite into one run_code transport plus a generated per-language SDK, sub-calls still guarded |
| Hermes | 92+ tools self-registering into named toolsets: terminal, files, 13 browser tools, vision/video/TTS, 14 kanban, delegation, cron, Home Assistant, platform tools; patch tool with 9 fuzzy strategies + V4A; seven swappable shell backends | execute_code (Programmatic Tool Calling): a Python script calls Hermes tools over Unix-socket RPC — intermediate results never enter context, and those turns refund the iteration budget |
| Kimi CLI | 19 tools wired per-agent in YAML as module:Class import paths with dependency injection; StrReplaceFile multi-edit; Shell via kaos (local or SSH), 5-min foreground cap, 24h background tasks | An agent's hands are a declarative, subsettable YAML manifest rather than code |
| Oh My Pi | 29 registered + 3 hidden tools; hashline content-hash-anchored patch language with auto-repair; in-process brush shell with persistent sessions; eval kernels (Python/JS/Ruby/Julia); 28-action DAP debugger; full LSP tool | Hashline: patches that fail loudly on stale context, wrapped in a grammar tolerant of LLM sloppiness |
| OpenCode | 17 tools, model-aware selection (GPT-5-class get apply_patch instead of edit/write); edit backed by a 9-strategy fuzzy-replacer cascade with LSP diagnostics fed back; shell commands parsed by tree-sitter for permissions | Tree-sitter-parsed shell (bash + powershell WASM grammars) drives the permission engine |
| Pi | Exactly 7 tools: read, bash, edit, write, grep, find, ls; multi-edit anchored to the original file; bash spawns the user shell per command with a BashSpawnHook for rerouting; auto-downloads pinned ripgrep/fd | Batched multi-edit where all edits anchor to the original file, forbidding overlapping/incremental edit bugs |

**Analysis.** Tool counts span an order of magnitude — Pi's 7 to Hermes' 96 — and the count *is* the philosophy. Codex and Pi bet on shell fluency; Hermes and dsh bet on a tool for everything; Claude Code and Oh My Pi sit in a rich middle where the tools themselves are deep (Oh My Pi's DAP debugger and hashline patches make it the strongest single pair of hands for code surgery). The most significant convergence is code mode: four bodies (Codex, dsh, Hermes, OpenCode) independently evolved a way to collapse tool-call chains into model-written programs, each with a different containment strategy (V8 isolate, guarded re-entry, Unix-socket RPC, hand-written AST interpreter).

### 3.6 Digestive — ingesting files, repos, and the web

| Harness | How it works | Standout |
|---|---|---|
| Claude Code | Read handles text/images/PDFs/notebooks; in-process ripgrep and mtime-sorted file index; @-mentions with size guards; WebFetch (Turndown HTML→markdown, cached) + WebSearch | The harness's own JSONL transcript archive is exposed as a searchable corpus — the agent can eat its own history |
| Codex | Intentionally thin: no built-in file-read/grep — the model eats through the shell; nucleo fuzzy search powers only the TUI picker; AGENTS.md discovery; images + realtime voice; web via hosted web_search | The absence is the design: zero dedicated ingestion tools while competitors ship read/grep/glob suites |
| dsh | Seam-per-substance: ctx.fs providers (local or E2B remote), durable attachment store for images, packaged ripgrep with spilled over-cap results, three web-search backends, LSP tool, AGENTS.md-compatible instructions | Pointing ctx.fs and ctx.subprocess at E2B moves read/write/grep/bash/LSP to a remote Linux world with zero tool forks |
| Hermes | read_file with document extraction (Jupyter, DOCX, XLSX, PDF via firecrawl-anydoc); ripgrep-backed search_files; seven-provider web search registry with capability fallback; vision/video/voice-memo ingestion | Graceful-degradation search: seven providers falling all the way to free DuckDuckGo, so web ingestion works with zero API keys |
| Kimi CLI | ReadFile (1000 lines, negative offsets for tailing, media sniffing → ReadMediaFile); real ripgrep; FetchURL tries Moonshot server-side fetch then trafilatura; merged AGENTS.md ingestion | Self-provisioning ripgrep: Grep downloads and installs its own platform binary on demand |
| Oh My Pi | One `read` tool ingests files, PDFs, SQLite DBs, archives, notebooks, images, and URLs (Rust html→markdown; markit for docx/pptx/xlsx/epub); in-process ripgrep/globset + ast_grep; 23-provider web search chain | Uniform ingestion: PDFs, SQLite files, tarballs, and arxiv URLs all flow through the same `read` tool with the same anchor semantics |
| OpenCode | Read returns images/PDFs as base64 attachments with resize; pinned per-platform ripgrep; webfetch (htmlparser2+Turndown); websearch A/B-routes Exa vs Parallel; 38-server auto-downloading LSP subsystem | Websearch A/B tests two backends deterministically by session-ID checksum |
| Pi | Deliberately thin: read (text + images with vision-capability check), grep/find/ls over auto-downloaded ripgrep/fd; no PDF, no URL-fetch tool — web via bash curl or extensions | Non-vision models get a graceful degradation note instead of an error when reading an image |
| | | |

**Analysis.** No harness grades exceptional here, and none has a semantic/embedding index of the repo — every single body does code understanding grep-shaped, which is the field's most striking shared absence. Oh My Pi has the widest gullet (SQLite databases and tarballs through the same read tool), Hermes the most resilient web intake (seven-provider fallback), and Claude Code the most self-referential (grepping its own past transcripts as a food source). Codex and Pi are deliberately thin-mouthed by philosophy, which is why they hold the only "basic" grades: they eat through their hands.

### 3.7 Nervous — events and hooks

| Harness | How it works | Standout |
|---|---|---|
| Claude Code | 15 hook events with matchers from settings layers, plugins, and skill/agent frontmatter; three handler types: command (shell), prompt (LLM-evaluated), agent (subagent adjudicates); PermissionRequest hooks can auto-approve/deny | Hooks are not just shell scripts: an LLM or a full subagent can adjudicate a lifecycle event |
| Codex | Two systems: an ~81-variant EventMsg wire protocol, plus 11 "Claude-style" lifecycle hooks with four handler types (command, mcp_tool, prompt, agent); PreToolUse can deny, rewrite input, or inject context | A hook can be an MCP tool call, a prompt, or a whole sub-agent |
| dsh | The Cordis typed bus IS the architecture: 59 harness-owned events in emit/serial/waterfall modes; a CI-verified generated producer/consumer matrix; hooks-claude-code and hooks-codex bridges run rivals' hook configs unchanged | Drop-in compatibility bridges run existing Claude Code and Codex hook configs on dsh's own waterfalls |
| Hermes | 37 plugin hooks with a documented transform/observer taxonomy + shell-script hooks with a JSON wire protocol + an 8-event gateway HookRegistry | The shell-hook protocol accepts both Hermes-canonical and Claude-Code-style directive JSON — existing Claude Code and Cursor hooks are drop-in reusable |
| Kimi CLI | 13 user hook events (config.toml shell commands, fail-open, PreToolUse/UserPromptSubmit can block); the Wire event bus (~30 typed pydantic messages) persisted per-session and served over stdio/WebSocket | The internal event bus IS the external protocol: the same messages drive the TUI, disk replay, and embedders |
| Oh My Pi | Typed AgentEvent stream + 25 hook-subscribable event types (45 for in-process extensions, incl. provider request/response interceptors); hooks get a narrowed UI context to drive TUI dialogs | Hooks can return modified messages and modified tool results — a mutation pipeline, not just a listener |
| OpenCode | Two generations: a global EventEmitter bus bridged over SSE/WebSocket, and a schema-first manifest of ~53 typed events where durable events carry aggregateID/seq/version; plugins hook 21 lifecycle points | Durable events double as an event-sourcing log — sessions replayable and syncable across devices with single-writer total order |
| Pi | ExtensionAPI with 34 typed lifecycle events, many interceptors: tool_call can block, tool_result can rewrite, context can transform the message array, before_provider_request can mutate the wire payload | Hooks reach the HTTP layer — extensions rewrite the raw provider payload, which is how custom providers are built |

**Analysis.** The most philosophically divided organ. One camp treats hooks as external automation points for users (Claude Code, Codex, Kimi — shell commands with JSON stdin); the other makes the event system the harness's own internal skeleton (dsh's waterfalls, OpenCode's event-sourcing, Pi's interceptors). dsh's is the strongest as pure nervous tissue — 59 typed events with a CI-verified wiring diagram — but Claude Code and Codex pioneered the oddest adaptation: hooks whose *handler is itself an LLM or subagent*. A remarkable ecosystem signal: three independent bodies (dsh, Hermes, Codex-via-"Claude-style" naming) ship compatibility layers for Claude Code's hook format, making it the field's de facto reflex vocabulary.

### 3.8 Immune — permissions and sandboxing

| Harness | How it works | Standout |
|---|---|---|
| Claude Code | Five permission modes with wildcard allow/deny rules; dual-OS sandbox (macOS sandbox-exec SBPL, Linux bubblewrap + seccomp + socat proxy); managed enterprise policySettings above all user config | A 15-heuristic shell-injection analyzer (IFS abuse, /proc/environ reads, obfuscated flags) runs before any Bash permission decision |
| Codex | ~10 crates deep: approval × sandbox policy matrix; native sandboxes on all three OSes (Seatbelt, Landlock+seccomp, Windows restricted-token); execpolicy rule language; MITM network proxy; pre-main process hardening | Guardian: an LLM adjudicating another LLM's permission requests, returning strict JSON allow/deny, failing closed |
| dsh | Fail-closed approval waterfall with durable audit pairs; three-mode file-effect policy; Linux bwrap→fail-closed Landlock launcher, macOS Seatbelt, Windows restricted-token ACLs; secrets as references (apiKeyEnv); network confinement explicitly out of scope | A fail-closed native Landlock launcher and a genuine Windows restricted-token sandbox — Windows confinement most rivals lack |
| Hermes | No kernel sandbox — isolation via choice of non-local terminal backend; pattern-based approval with aux-LLM "smart mode"; threat-pattern library scoped by attack class; skills AST-audited on install; Tirith pre-exec scanner | Threat patterns anchor on C2-specific vocabulary rather than "bossy English", with blocking only where the user can intervene |
| Kimi CLI | Approval-only, no sandbox of any kind — the system prompt states the environment is not sandboxed; approve/approve-for-session/reject-with-feedback; soft path hygiene; sensitive-file read blocklist | The subagent rejection message instructs a denied subagent not to "bypass this restriction through indirect means" — social-contract defense |
| Oh My Pi | Tiered approval: every tool declares a capability tier (possibly computed per-args), approval mode caps what auto-approves; bash interceptor redirects shell patterns to safer native tools; explicit seam for host-provided OS sandboxes | Function-valued approval tiers: a tool's risk tier is computed from its actual arguments at call time |
| OpenCode | Wildcard permission-rule engine, last-match-wins across merged rulesets; tree-sitter decomposes bash into per-command patterns; .env reads default to ask; subagents get narrowed rulesets; no OS sandbox | Session-wide reject cascade: denying one permission auto-rejects every pending request — one "no" stops the whole burst |
| Pi | Explicitly minimal, honestly documented ("No Built-in Sandbox"); Project Trust gates what gets *loaded* from a repo, not what the model does; permission gates ship as example extensions; isolation delegated to containers/VMs | Trust guards what gets LOADED, not what the model DOES — a deliberate inversion, defended in writing |

**Analysis.** The starkest split in the entire dissection. Three bodies have real kernel-level immune systems (Codex on all three OSes plus a network MITM proxy — the deepest organ in any harness; Claude Code on two; dsh on three including a rare genuine Windows sandbox), while the other five have none at all and defend with approval prompts, pattern matching, and delegation to containers. The frontier adaptation is LLM-adjudicated immunity, evolved twice: Codex's fail-closed Guardian reviewer and Hermes' smart-approval auxiliary model. Kimi and Pi hold the honest low ground — both *document* their lack of containment rather than simulating one, with Pi arguing a partial sandbox is a misleading boundary.

### 3.9 Memory — persistence and learning

| Harness | How it works | Standout |
|---|---|---|
| Claude Code | JSONL transcripts + history.jsonl; file checkpointing for /rewind (default on); auto-memory MEMORY.md with linked topic files and curation instructions; templated session-memory .md — all agent-greppable | Three-layer persistence: checkpointed file rewind, autonomous curated MEMORY.md, and templated session-memory |
| Codex | zstd-compressed JSONL rollouts + SQLite state DB; resume/fork/archive as CLI commands; autonomous two-phase pipeline: leased extraction jobs → git-baselined consolidation by a sandboxed sub-agent, with usage-count feedback | Memory as a leased distributed job system, consolidated by a sub-agent working over a git diff of the memory workspace |
| dsh | Append-only SessionEvent log (JSONL or SQLite); fork-as-replay with durable lineage; long-term memory deliberately absent from core — delegated to external MCP memory servers; session-query tools search past logs | The invariant that model-visible equals logged makes any fork provably faithful |
| Hermes | 13,675-line SQLite store with FTS5 full-text search across all past conversations (custom CJK tokenizer); MEMORY.md/USER.md frozen snapshots; autonomous skill creation + background curator; learning graph | The closed learning loop: the agent writes its own skills, a background curator maintains them, and FTS5 makes past conversations queryable memory |
| Kimi CLI | Sessions as context JSONL (with embedded checkpoints) + wire.jsonl replay + state.json; /undo, /fork, D-Mail revert all share checkpoint records; subagent contexts persisted and resumable; no long-term memory | Checkpoint records embedded in the context JSONL make history revert a first-class primitive |
| Oh My Pi | Append-only JSONL entry trees with branch/fork; pluggable backends (file, Redis, SQL, indexed); imports Claude Code and Codex session stores natively; memory backends off/local/mnemopi (SQLite+embeddings)/hindsight; autolearn distills sessions into skills | Reads competitors' brains: imports Claude Code and Codex session files directly |
| OpenCode | SQLite via drizzle; shadow git repo snapshots the worktree every step, powering message-level revert; durable-event sync for cross-device replay; sessions shareable as web pages; no learned memory | A shadow git repo (separate --git-dir) snapshots every step — revert without touching the user's real git history |
| Pi | JSONL tree sessions with in-file branching via id/parentId; switching branches auto-summarizes the branch you leave; AGENTS.md/CLAUDE.md context files; no auto-memory | In-file tree branching: forks live inside the same JSONL file as parent links instead of copied files |

**Analysis.** Session persistence is universal; *learning* is the differentiator. Four bodies close the loop from experience to durable knowledge — Codex's leased-job pipeline is the most industrial, Hermes' skill-writing-plus-curator the most organism-like, Claude Code's curated MEMORY.md the most established, Oh My Pi's autolearn the most integrated with its skills DNA — while dsh, Kimi, Pi, and OpenCode deliberately stop at replayable transcripts. The second axis is time travel: checkpointed revert evolved independently in Claude Code (/rewind), Kimi (D-Mail), OpenCode (shadow-git snapshots), and Oh My Pi (checkpoint/rewind tools), each with a different substrate.

### 3.10 Reproductive — subagents and swarms

| Harness | How it works | Standout |
|---|---|---|
| Claude Code | Task tool with typed built-in agents (Explore on haiku, Plan, Bash...) + custom .md agents with model/tools/hooks frontmatter; backgrounded with progress tracking; gated agent teams: TeamCreate/SendMessage, teammate hooks, task dependencies | Agent teams as a native organ: peer messaging and teammate-idle hooks, beyond every rival's parent→child-only model |
| Codex | Two generations of collab tools (spawn/send/wait/interrupt/list); TOML agent roles (built-ins: explorer, awaiter); internal asexual reproduction everywhere (guardian reviewers, memory consolidators); Codex Cloud remote workers | The "awaiter" role: a deterministic polling drone whose whole system prompt is rules for waiting — division of labor down to patience itself |
| dsh | Six subagent providers behind one seam: in-process spawn/fork, child harness over stdio, ACP agents, and Claude Code and Codex as providers; continuable background children; unified jobs runtime; experimental Agent Teams (roster, task board, mailbox, 10 tools) | Claude Code and Codex mounted as interchangeable subagent providers — the org chart can contain rival products |
| Hermes | delegate_task (single/batch/background) with blocked-tool inheritance; plus a kanban swarm: a dispatcher claims board tasks and spawns worker subprocesses in git worktrees with heartbeats and crash recovery; built-in cron | Two reproduction modes: in-process delegation and an out-of-process kanban swarm with crash-recovery accounting |
| Kimi CLI | Agent tool spawning YAML-defined types (coder, explore, plan); subagents are real persisted KimiSoul instances, resumable by agent id; foreground or detached background processes reconciled on restart | Resumable persisted subagents: a parent can re-open a conversation with a previous child |
| Oh My Pi | task tool from markdown agent definitions; parallel with concurrency caps; git-worktree or snapshot isolation returning delta patches with ownership tracking; structured JSON-schema outputs; persisted revival | Worktree-isolated subagents hand back delta patches instead of mutating the shared checkout |
| OpenCode | Subagents are child sessions; 7 native agents (build, plan, explore + hidden utility agents); depth-limited, narrowed permissions; resumable via task_id; experimental background mode with result injection | Resumable subagents plus mid-flight promotion of a foreground task to background |
| Pi | None built-in, on purpose; the canonical pattern ships as an example extension spawning pi processes in RPC mode with markdown agent definitions and workflow presets | Subagents-as-an-example: full orchestration exists in-tree, but only as copyable user-space code |

**Analysis.** Three bodies have evolved past parent→child into genuine societies: Claude Code's native agent teams with peer messaging, Hermes' kanban swarm with heartbeats and crash-recovery accounting, and dsh's provider-seam approach whose most audacious move is mounting *competing products* as its own offspring. Codex reproduces mostly inward — its guardians, awaiters, and memory consolidators are internal organs implemented as agents. Pi's vestigial grade is a thesis, not a failure: keep the core single-agent, let orchestration live in user space. The common convergent trait among the middle tier is resumability — Kimi, OpenCode, and Oh My Pi all made children persistent conversations rather than fire-and-forget calls.

### 3.11 Endocrine — configuration and provider abstraction

| Harness | How it works | Standout |
|---|---|---|
| Claude Code | Five settings layers (user/project/local/flag/policy) + large env-var battery; Claude-models-only across four transports (Anthropic, Bedrock, Vertex, Azure Foundry); Statsig + GrowthBook remote flags | Server-side endocrine control: dozens of tengu_* gates let Anthropic switch organs on or off remotely per org |
| Codex | Layered TOML with explicit numeric precedence incl. MDM-managed and enterprise cloud bundles; ~124 typed feature flags; Responses-API-only wire (chat completions removed); 5 built-in providers + custom | Enterprise glands most harnesses lack: MDM domains and cloud-delivered config bundles as first-class layers |
| dsh | Configuration IS the architecture: ordered patch algebra over plugin rows, dumpable/diffable/hot-reloaded; DeepSeek first-party adapter + generic pi-ai multi-provider adapter (any OpenAI-compatible endpoint by pure config) | There are no feature flags — every capability toggle is a patch row in the same YAML algebra |
| Hermes | config.yaml with named profiles; ~37 first-class providers + custom, riding a models.dev registry (4,000+ models, 109+ providers) with ETag caching; protocol adapters; credential pools rotating multiple keys | models.dev as the provider database — any new provider is mostly data, not code |
| Kimi CLI | One pydantic-validated config.toml; 6 provider types via kosong + any OpenAI-compatible endpoint; managed Kimi Code platform via OAuth device flow with keyring storage; no project-level config layer | Managed platform providers: OAuth login auto-populates and refreshes the models map |
| Oh My Pi | Layered config under a ~5,300-line typed schema; model roles (main/smol/slow/plan); bundled 300k-line models.json with 64 providers; a dialect layer (~12 dialects) for non-function-calling models | The dialect system: in-band tool-calling prompts give open models without function-calling the same full tool surface |
| OpenCode | Deep-merged config layers + ~35 env flags; two-headed model layer: Vercel AI SDK path plus an in-house client speaking 5 wire protocols; models.dev catalog (75+ providers); plugins can inject whole auth flows | A protocol-level in-house LLM client behind the same seam as the AI SDK |
| Pi | Two settings layers (global + trusted project); ~40 built-in providers in pi-ai over a smaller set of wire APIs; generated typed model catalog refreshed by CI rather than runtime fetches | Compile-time model catalog: typed model/pricing data for every provider, hydrated by CI scripts |

**Analysis.** Provider strategy is the clearest fault line: Claude Code (Claude-only) and Codex (Responses-only) are monogamous by design, while Hermes, Oh My Pi, OpenCode, and Pi are radically polygamous (37–75+ providers), with two of them (Hermes, OpenCode) outsourcing the provider database itself to the community-run models.dev. Oh My Pi's dialect layer is the most consequential single adaptation — it extends the entire tool-using body plan to models that lack function calling. On the config side, dsh is the purest organism (config *is* the body plan), while Codex and Claude Code have grown the enterprise glands (MDM, managed policy, remote gates) the independents lack.

### 3.12 Skin — UI surfaces

| Harness | How it works | Standout |
|---|---|---|
| Claude Code | React/Ink-style TUI with Yoga layout, themes, vim mode; --print headless with json/stream-json; VS Code extension, Chrome extension, claude.ai session teleport | One control-plane protocol (control_request/response) serves SDK embedding, IDE surfaces, and cloud teleport alike |
| Codex | ratatui TUI with ~60 slash commands, themes, vim mode; headless exec with JSONL + output schema; app-server JSON-RPC daemon for VS Code/Desktop/remote control; MCP server mode; cloud task browser | One engine, five skins |
| dsh | Primary surface is a Web UI at 127.0.0.1:3080 whose client is itself ~30 ui-* Cordis plugins; headless runner; ACP stdio server; JSON-RPC SDK server; deliberately no TUI | The UI obeys the same ontology as the backend: a settings card is added exactly the way a tool is |
| Hermes | ~30 messaging platforms (Telegram, Discord, Slack, WhatsApp, Signal, iMessage, WeChat...) via one gateway with cross-platform continuity; Ink-fork TUI; Electron desktop; React web; ACP for Zed | ~30 platform surfaces from one gateway — genuinely messaging-native, not a chat bolt-on |
| Kimi CLI | Six surfaces off one wire protocol: prompt-toolkit shell, --print, ACP, --wire JSON-RPC, FastAPI+React web app (one process per session), React session visualizer | A bundled self-hosted web app shipped inside a terminal CLI, sharing session storage with the shell |
| Oh My Pi | Custom pi-tui with kitty-graphics/sixel inline images, mouse, LaTeX rendering; print/JSON, JSON-RPC, ACP, IRC bridge, collab web UI, browser-relay extension, SSH, native voice STT/TTS | Terminal images done natively — bitmaps, diagrams, screenshots render inline from the Rust addon |
| OpenCode | SolidJS TUI (opentui, 33 themes); run/serve/attach CLI; Electron desktop; web app; hosted console; VS Code extension; ACP; Slack; GitHub bot; shareable session pages | A SolidJS reactive renderer targeting the terminal — TUI, web, and desktop share one component philosophy and one server API |
| Pi | From-scratch pi-tui framework (differential rendering, CSI 2026, inline images, native darwin/win32 modules); interactive, print, JSON, RPC modes; HTML session export; experimental CBOR remote sessions | A published TUI library whose components extensions can replace wholesale — even games ship as examples |

**Analysis.** Hermes has the widest skin by an enormous margin — no other body lives in messaging apps at all, let alone ~30 of them — while OpenCode has the most *architecturally* coherent skin (every surface a client of one server API). Three harnesses (Pi, Oh My Pi, OpenCode) considered existing TUI frameworks inadequate and wrote their own renderers. The quiet convergence is ACP: five bodies (Hermes, Kimi, Oh My Pi, OpenCode, Pi via RPC-adjacent modes, dsh) expose editor-embeddable protocol surfaces, signaling that "the terminal" is no longer assumed to be the primary habitat.

### 3.13 DNA — extensibility

| Harness | How it works | Standout |
|---|---|---|
| Claude Code | Plugins from marketplaces (url/git/npm/file) bundling commands, agents, hooks, skills, MCP servers; SKILL.md unified with slash commands; MCP client with six transports + OAuth; Agent SDK | Deferred MCP tool loading with in-band ToolSearch — tool schemas become a searchable index instead of a context tax |
| Codex | Plugins with marketplaces (model can propose installs); SKILL.md skills; bidirectional MCP (client with BM25 deferred-tool search + server mode); TS/Python SDKs; /import migrates settings from rivals ('cla' and 'cur') | Deferred tools + BM25 tool_search keep the model-visible list small while the ecosystem stays large |
| dsh | Any npm package can be a plugin, mounted by config row with HMR; Claude-compatible SKILL.md; MCP client; Claude Code & Codex hooks compat; twin SDKs; the opt-in cordis_* toolset lets the model write and hot-mount new plugins into its own runtime | The model can define and mount new plugins into the very runtime running it — sandboxed, audited self-modification |
| Hermes | ~100 bundled plugins (37 providers, 22 platforms...); agentskills.io-standard skills with hub sync, linting, AST audit, and the self-improvement lifecycle; MCP client AND server; ACP; datagen/eval tooling | Skills as reproductive DNA: agent-authored, hub-syncable, audited on install, usage-tracked, curated by a background model |
| Kimi CLI | Skills discovered cross-brand (~/.kimi, ~/.claude, ~/.codex, ~/.agents); flow skills; plugins with subprocess tools; MCP client with OAuth; custom agent YAML with inheritance; kimi-sdk | Flow skills: a mermaid/D2 flowchart in a skill file compiles into an executable control-flow graph the LLM walks |
| Oh My Pi | Hooks + in-process extensions + git/marketplace plugins + custom tools/commands; SKILL.md skills incl. autolearn-managed; MCP client with OAuth + Smithery; embeddable SDK; Claude Code path/session interop | Layered extensibility with a compatibility conscience: legacy pi plugins, Claude-style skills, and its own API load side by side |
| OpenCode | npm plugins (21 hooks) that can add tools/auth/providers; drop-in custom tools; Claude-compatible skills + remote registries; markdown commands; full MCP client; code-mode confined interpreter; generated JS SDK | Code mode: a hand-written confined JS interpreter (acorn AST, zero eval) turns the MCP catalog into a scriptable API |
| Pi | In-process TS extensions (jiti) with 34 events + tool/command/provider/UI registration; agentskills.io skills; pi packages via npm/git; SDK; deliberately no MCP, defended in a linked essay | ~78 in-tree example extensions form the de facto standard library — plan mode, sandboxes, even Doom as user-space code |

**Analysis.** The most evolved organ across the field — six of eight exceptional — and the one where the ecosystem visibly interbreeds: SKILL.md/agentskills.io is now a cross-species genetic code (implemented by seven of eight; Kimi even reads skills out of rivals' home directories). The frontier is self-modification: dsh's cordis_* tools and Hermes' agent-authored skill lifecycle both let the organism rewrite its own genome mid-life, in sandboxed and audited ways. Pi is the lone MCP refusenik, with a written defense; Codex and Hermes alone run MCP in both directions. The deferred-tool-search pattern (Claude Code's ToolSearch, Codex's BM25 tool_search) is a shared answer to the same disease: tool-schema context bloat.

---

## 4. Key Metrics

| Metric | Claude Code | Codex | dsh | Hermes | Kimi CLI | Oh My Pi | OpenCode | Pi |
|---|---|---|---|---|---|---|---|---|
| **Language** | TypeScript (Bun bundle) | Rust (~135 crates) | TypeScript (Node ESM) + C11 launcher | Python core + TS UIs | Python 3.12+ asyncio | TypeScript (Bun) + Rust N-API | TypeScript (Bun, Effect-TS) | TypeScript (Node ESM / Bun binaries) |
| **Size** | 84MB minified JS (~1M+ LOC equiv.) | ~1.4M LOC Rust | ~254K LOC TS | ~2.4M LOC (1.8M Py + 570K TS) | ~52K LOC Py core (+~40K TS) | ~750K TS + ~210K Rust | ~667K LOC TS | ~146K LOC TS |
| **Built-in tools** | 28 | 34 | 59 | 96 | 19 | 32 | 17 | 7 |
| **Hook events** | 15 | 11 | 59 (typed bus events) | 37 (+8 gateway) | 13 | 25 (45 for extensions) | 21 | 34 |
| **Providers** | Claude only, 4 backends | Responses-only: 5 built-in + custom | DeepSeek + pi-ai catalog (any OpenAI-compatible) | ~37 first-class + models.dev (109+) | 6 types + any OpenAI-compatible | 64 in catalog + ~12 dialects | 75+ via models.dev, 5 wire protocols | ~40 built-in |
| **Sandbox** | macOS SBPL + Linux bwrap/seccomp; 15-heuristic bash analyzer | Seatbelt / Landlock+seccomp / Windows tokens + MITM proxy + Guardian LLM | bwrap→Landlock / Seatbelt / Windows ACL; E2B remote | None (kernel); 7 terminal backends + Tirith scanner | None — approval only | None built-in; per-args approval tiers + host seam | None; tree-sitter permission engine | None; Project Trust gates loading |
| **Subagents** | Typed agents + background + agent teams (peer messaging) | Collab tools v1/v2, TOML roles, cloud tasks | 6 providers incl. Claude Code & Codex; agent teams | delegate_task + kanban swarm in git worktrees | YAML agent types, resumable persisted instances | Markdown agents, worktree isolation, delta patches | Child sessions, 7 native agents, resumable | None built-in (example extension) |
| **UI** | React/Ink TUI, headless, IDE, Chrome ext, cloud teleport | ratatui TUI, exec JSONL, app-server, MCP server, cloud | Web UI (Cordis plugin tree), headless, ACP; no TUI | ~30 messaging platforms, TUI, desktop, web, ACP | Shell, print, ACP, wire, web app, visualizer | pi-tui (kitty/sixel), RPC, ACP, IRC, collab web, voice | SolidJS TUI, desktop, web, console, VS Code, Slack, GitHub bot | pi-tui, print, JSON, RPC, HTML export |

---

## 5. Evolutionary Lineages

### Shared ancestry and horizontal gene transfer

- **The Pi lineage.** Oh My Pi shares Pi's core package anatomy (pi-agent-core, pi-ai, pi-tui) and ships legacy-pi plugin compatibility shims — a maximalist descendant of Pi's minimalist body plan. dsh's generic multi-provider adapter is built over the `@earendil-works/pi-ai` catalog, carrying the pi-ai gene into a third organism.
- **Claude Code as the field's reference genome.** Codex's hook system self-describes as "Claude-style", and its external-agent-migration crate imports settings, hooks, MCP servers, and memory files from competitors under the obfuscated codenames "cla" and "cur". dsh ships hooks-claude-code and hooks-codex bridges that run rivals' hook configs unchanged — and mounts Claude Code and Codex themselves as subagent providers. Hermes' shell-hook wire protocol accepts Claude-Code-style directive JSON, making Claude Code and Cursor hooks drop-in reusable. Oh My Pi reads Claude Code's config paths and imports both Claude Code and Codex session files. Kimi discovers skills in ~/.claude and ~/.codex. OpenCode loads CLAUDE.md.
- **The SKILL.md genetic code.** Skills-as-markdown is now cross-species: Claude Code, Codex, dsh (Claude-compatible), Hermes, Kimi, Oh My Pi, and OpenCode all implement it, with Hermes, Pi, and Oh My Pi's ecosystem aligning on the agentskills.io standard. OpenCode's edit tool separately credits its fuzzy-replacer lineage to cline and gemini-cli.
- **Shared exo-organs.** Hermes and OpenCode both outsource their provider databases to models.dev; nearly everyone carries ripgrep (in-process in Claude Code and Oh My Pi, bundled in dsh, pinned-download in OpenCode, Kimi, and Pi); five bodies grew ACP surfaces for editor embedding; the "Ralph loop" appears by name in both Kimi and dsh.

### The five biggest architectural divergences

1. **Kernel immunity vs. social immunity.** Codex, Claude Code, and dsh run OS-level sandboxes (Seatbelt/Landlock/seccomp, and for Codex and dsh even Windows restricted tokens); Hermes, Kimi, Oh My Pi, OpenCode, and Pi have none, defending instead with approval prompts, pattern analysis, backend choice, or — in Pi's case — a written argument that a partial sandbox is a misleading boundary.
2. **Shell-first vs. tool-maximal hands.** Codex ships zero read/grep/write tools and Pi ships exactly 7, betting on shell fluency; Hermes (96), dsh (59), Codex-by-identifier-count (34), Oh My Pi (32), and Claude Code (28) ship a dedicated organ for everything. The field disagrees by more than 10× on how many hands a body needs.
3. **Who owns compaction.** Local-only summarizers (Claude Code, dsh, Kimi, OpenCode, Pi) vs. bodies that delegate breathing to the provider's servers with local fallback (Codex remote v1/v2, Hermes' clamped hybrid, Oh My Pi's provider-native rung) — plus mechanisms nobody shares: snapcompact's vision-model bitmaps, dsh's replayable surface-replace events, Codex handing the model its own breathing tools.
4. **Monolithic core vs. organism-as-plugins.** Claude Code and Codex are sealed bodies with extension points at the edges; dsh's agent loop is itself a replaceable YAML row, and Pi ships plan mode, permissions, subagents, and MCP as user-space example extensions. The same features are core organs in one lineage and detachable limbs in the other.
5. **Monogamous vs. omnivorous endocrine systems.** Claude Code speaks only to Claude models (across four transports) and Codex removed chat-completions support to be Responses-only, while Hermes, OpenCode, Oh My Pi, and Pi court 37–75+ providers — with Oh My Pi's dialect layer going furthest, granting the full tool-using body plan even to open models with no function calling at all.

---

## 6. Provenance

Exactly what was dissected, and how. Claude Code is the one caveat row: no public source, so its organs were read out of an extracted release bundle six months older than the rest of the field — treat its grades as the least fresh in the matrix.

| Harness | Ref | Snapshot | Method |
|---|---|---|---|
| **Claude Code** | ~v2.1.47 | Feb 2026 | extracted bundle |
| **Codex** | e21bc76 | Aug 2026 | source |
| **dsh** | b150a55 | Aug 2026 | source |
| **Hermes** | 2eaa863 | Aug 2026 | source |
| **Kimi CLI** | cbc15c0 | Aug 2026 | source |
| **Oh My Pi** | 160ed43 | Aug 2026 | source |
| **OpenCode** | 03bba46 | Aug 2026 | source |
| **Pi** | 460191c | Aug 2026 | source |

Method for every "source" row: the upstream repository at the listed commit, read by eight parallel dissection agents and then adversarially re-verified against that same source.

---

*Every claim above is drawn from eight dissection JSONs — claude-code.json, codex.json, deepseek-harness.json, hermes-agent.json, kimi-cli.json, oh-my-pi.json, opencode.json, pi.json — each dated August 2026. Those JSONs are **not** in this repository; they live alongside it in `harness-exploration/anatomy/`. The tables in this file are the only in-repo record of the dissection; see §6 for the exact ref behind each one.*
