// GENERATED FILE — DO NOT EDIT BY HAND.
// Source: ANATOMY.md (parsed) + tools/curated.json (hand-curated: bodyplan, turn).
// Regenerate: node tools/gen-data.mjs   Check:  node tools/verify-data.mjs

export const DATA = {
  "divergences": [
    {
      "a": "codex",
      "b": "pi",
      "n": 1,
      "organ": "immune",
      "text": "Codex, Claude Code, dsh, and Grok run OS-level sandboxes (Seatbelt/Landlock/seccomp, for Codex and dsh even Windows restricted tokens, and for Grok a fail-closed startup that refuses to run unprotected); Hermes, Kimi, Oh My Pi, OpenCode, and Pi have none, defending instead with approval prompts, pattern analysis, backend choice, or — in Pi's case — a written argument that a partial sandbox is a misleading boundary.",
      "title": "Kernel immunity vs. social immunity"
    },
    {
      "a": "hermes",
      "b": "pi",
      "n": 2,
      "organ": "hands",
      "text": "Codex ships zero read/grep/write tools and Pi ships exactly 7, betting on shell fluency; Hermes (96), dsh (59), Grok (50 registered, 18 served), Codex-by-identifier-count (34), Oh My Pi (32), and Claude Code (28) ship a dedicated organ for everything. The field disagrees by more than 10× on how many hands a body needs.",
      "title": "Shell-first vs. tool-maximal hands"
    },
    {
      "a": "codex",
      "b": "claude",
      "n": 3,
      "organ": "lungs",
      "text": "Local-only summarizers (Claude Code, dsh, Grok, Kimi, OpenCode, Pi) vs. bodies that delegate breathing to the provider's servers with local fallback (Codex remote v1/v2, Hermes' clamped hybrid, Oh My Pi's provider-native rung) — plus mechanisms nobody shares: snapcompact's vision-model bitmaps, dsh's replayable surface-replace events, Grok's speculative prefire pass and grep-able segment archive, Codex handing the model its own breathing tools.",
      "title": "Who owns compaction"
    },
    {
      "a": "dsh",
      "b": "codex",
      "n": 4,
      "organ": "skeleton",
      "text": "Claude Code, Codex, and Grok are sealed bodies with extension points at the edges; dsh's agent loop is itself a replaceable YAML row, and Pi ships plan mode, permissions, subagents, and MCP as user-space example extensions. The same features are core organs in one lineage and detachable limbs in the other.",
      "title": "Monolithic core vs. organism-as-plugins"
    },
    {
      "a": "claude",
      "b": "opencode",
      "n": 5,
      "organ": "endocrine",
      "text": "Claude Code speaks only to Claude models (across four transports) and Codex removed chat-completions support to be Responses-only, while Hermes, OpenCode, Oh My Pi, and Pi court 37–75+ providers — with Oh My Pi's dialect layer going furthest, granting the full tool-using body plan even to open models with no function calling at all. Grok sits between the camps: 2 built-in models, but three wire protocols (including Anthropic Messages) and any OpenAI-compatible endpoint by config.",
      "title": "Monogamous vs. omnivorous endocrine systems"
    }
  ],
  "grades": {
    "digestive": {
      "claude": "developed",
      "codex": "basic",
      "dsh": "developed",
      "grok": "developed",
      "hermes": "developed",
      "kimi": "developed",
      "omp": "developed",
      "opencode": "developed",
      "pi": "basic"
    },
    "dna": {
      "claude": "exceptional",
      "codex": "developed",
      "dsh": "exceptional",
      "grok": "developed",
      "hermes": "exceptional",
      "kimi": "developed",
      "omp": "exceptional",
      "opencode": "exceptional",
      "pi": "exceptional"
    },
    "endocrine": {
      "claude": "developed",
      "codex": "developed",
      "dsh": "developed",
      "grok": "exceptional",
      "hermes": "exceptional",
      "kimi": "developed",
      "omp": "exceptional",
      "opencode": "exceptional",
      "pi": "developed"
    },
    "hands": {
      "claude": "exceptional",
      "codex": "developed",
      "dsh": "developed",
      "grok": "exceptional",
      "hermes": "exceptional",
      "kimi": "developed",
      "omp": "exceptional",
      "opencode": "exceptional",
      "pi": "developed"
    },
    "heart": {
      "claude": "developed",
      "codex": "developed",
      "dsh": "developed",
      "grok": "exceptional",
      "hermes": "exceptional",
      "kimi": "exceptional",
      "omp": "exceptional",
      "opencode": "developed",
      "pi": "developed"
    },
    "immune": {
      "claude": "developed",
      "codex": "exceptional",
      "dsh": "developed",
      "grok": "developed",
      "hermes": "developed",
      "kimi": "basic",
      "omp": "developed",
      "opencode": "developed",
      "pi": "basic"
    },
    "liver": {
      "claude": "developed",
      "codex": "developed",
      "dsh": "developed",
      "grok": "developed",
      "hermes": "developed",
      "kimi": "developed",
      "omp": "developed",
      "opencode": "developed",
      "pi": "developed"
    },
    "lungs": {
      "claude": "exceptional",
      "codex": "exceptional",
      "dsh": "developed",
      "grok": "exceptional",
      "hermes": "exceptional",
      "kimi": "developed",
      "omp": "exceptional",
      "opencode": "exceptional",
      "pi": "developed"
    },
    "memory": {
      "claude": "exceptional",
      "codex": "exceptional",
      "dsh": "developed",
      "grok": "exceptional",
      "hermes": "exceptional",
      "kimi": "developed",
      "omp": "exceptional",
      "opencode": "developed",
      "pi": "developed"
    },
    "nervous": {
      "claude": "exceptional",
      "codex": "developed",
      "dsh": "exceptional",
      "grok": "developed",
      "hermes": "exceptional",
      "kimi": "developed",
      "omp": "developed",
      "opencode": "exceptional",
      "pi": "exceptional"
    },
    "reproductive": {
      "claude": "exceptional",
      "codex": "developed",
      "dsh": "exceptional",
      "grok": "exceptional",
      "hermes": "exceptional",
      "kimi": "developed",
      "omp": "developed",
      "opencode": "developed",
      "pi": "vestigial"
    },
    "skeleton": {
      "claude": "developed",
      "codex": "exceptional",
      "dsh": "developed",
      "grok": "exceptional",
      "hermes": "developed",
      "kimi": "developed",
      "omp": "exceptional",
      "opencode": "exceptional",
      "pi": "developed"
    },
    "skin": {
      "claude": "developed",
      "codex": "developed",
      "dsh": "developed",
      "grok": "developed",
      "hermes": "exceptional",
      "kimi": "developed",
      "omp": "exceptional",
      "opencode": "exceptional",
      "pi": "exceptional"
    }
  },
  "harnesses": [
    {
      "bodyplan": {
        "aperture": "normal",
        "armor": 0.7,
        "mass": 0.65,
        "tether": 0
      },
      "color": "#6ee7b7",
      "id": "claude",
      "identity": "the apex omnivore: a heavyweight body with every organ present and most of them oversized — richest tool suite, deepest hook system, and a context-breathing apparatus no rival matches",
      "metrics": {
        "hooks": "15",
        "language": "TypeScript (Bun bundle)",
        "providers": "Claude only, 4 backends",
        "sandbox": "macOS SBPL + Linux bwrap/seccomp; 15-heuristic bash analyzer",
        "size": "84MB minified JS (~1M+ LOC equiv.)",
        "subagents": "Typed agents + background + agent teams (peer messaging)",
        "tools": "28",
        "ui": "React/Ink TUI, headless, IDE, Chrome ext, cloud teleport"
      },
      "metricsNum": {
        "hooks": 15,
        "locK": 1000,
        "providers": {
          "n": 1,
          "open": false
        },
        "tools": 28
      },
      "name": "Claude Code",
      "provenance": {
        "date": "Feb 2026",
        "method": "extracted bundle",
        "ref": "~v2.1.47"
      }
    },
    {
      "bodyplan": {
        "aperture": "small",
        "armor": 1,
        "mass": 0.72,
        "tether": 0
      },
      "color": "#38bdf8",
      "id": "codex",
      "identity": "a draft horse in body armor: massive native musculature, triple-redundant immune system, and a surprisingly small mouth — it eats through its hands (the shell), not through built-in senses",
      "metrics": {
        "hooks": "11",
        "language": "Rust (~135 crates)",
        "providers": "Responses-only: 5 built-in + custom",
        "sandbox": "Seatbelt / Landlock+seccomp / Windows tokens + MITM proxy + Guardian LLM",
        "size": "~1.4M LOC Rust",
        "subagents": "Collab tools v1/v2, TOML roles, cloud tasks",
        "tools": "34",
        "ui": "ratatui TUI, exec JSONL, app-server, MCP server, cloud"
      },
      "metricsNum": {
        "hooks": 11,
        "locK": 1400,
        "providers": {
          "n": 5,
          "open": false
        },
        "tools": 34
      },
      "name": "Codex",
      "provenance": {
        "date": "Aug 2026",
        "method": "source",
        "ref": "e21bc76"
      }
    },
    {
      "bodyplan": {
        "aperture": "normal",
        "armor": 0.8,
        "mass": 0.38,
        "tether": 1
      },
      "color": "#fb923c",
      "id": "dsh",
      "identity": "an octopus: almost no rigid skeleton — a typed nervous system (Cordis) wearing ~230 detachable plugin-organs, where even the heart and hands are limbs that regrow from config",
      "metrics": {
        "hooks": "59 (typed bus events)",
        "language": "TypeScript (Node ESM) + C11 launcher",
        "providers": "DeepSeek + pi-ai catalog (any OpenAI-compatible)",
        "sandbox": "bwrap→Landlock / Seatbelt / Windows ACL; E2B remote",
        "size": "~254K LOC TS",
        "subagents": "6 providers incl. Claude Code & Codex; agent teams",
        "tools": "59",
        "ui": "Web UI (Cordis plugin tree), headless, ACP; no TUI"
      },
      "metricsNum": {
        "hooks": 59,
        "locK": 254,
        "providers": {
          "n": null,
          "open": true
        },
        "tools": 59
      },
      "name": "dsh",
      "provenance": {
        "date": "Aug 2026",
        "method": "source",
        "ref": "b150a55"
      }
    },
    {
      "bodyplan": {
        "aperture": "normal",
        "armor": 0.75,
        "mass": 0.8,
        "tether": 0
      },
      "color": "#94a3b8",
      "id": "grok",
      "identity": "A chimera in a lab coat: a 1.7M-line Rust body that stitched rivals' organs onto its own skeleton — verbatim Codex and OpenCode hands live inside its tool registry, Claude's and Cursor's config genomes are read natively — while underneath, one leader heart per machine multiplexes every surface over ACP through a Unix socket.",
      "metrics": {
        "hooks": "15 (command + http handlers)",
        "language": "Rust (93 crates); binary xai-grok-pager, installed as grok",
        "providers": "2 built-in + any OpenAI-compatible endpoint (Chat Completions / Responses / Anthropic Messages wires)",
        "sandbox": "Seatbelt / Landlock+seccomp+bwrap, fail-closed at startup, hook-write-deny; LLM auto-mode classifier failing closed; no Windows, no network proxy",
        "size": "~1.69M LOC Rust (93-crate workspace, incl. tests)",
        "subagents": "spawn_subagent depth-1, 32 concurrent, background-by-default, resumable, CoW-worktree pool; Rhai workflows with replay journal",
        "tools": "50 registered across 5 namespaces (32 native + verbatim Codex and OpenCode ports + concise + hashline variants); 18 served by default",
        "ui": "ratatui TUI (native scrollback), headless ×4 formats, ACP, leader socket, cloud relay WS, serve WS, dashboard, voice"
      },
      "metricsNum": {
        "hooks": 15,
        "locK": 1690,
        "providers": {
          "n": 2,
          "open": true
        },
        "tools": 50
      },
      "name": "Grok Build",
      "provenance": {
        "date": "Aug 2026",
        "method": "source",
        "ref": "07b2f71 (v1.0.8)"
      }
    },
    {
      "bodyplan": {
        "aperture": "normal",
        "armor": 0.3,
        "mass": 1,
        "tether": 0.3
      },
      "color": "#f472b6",
      "id": "hermes",
      "identity": "a blue whale with a hive of symbiotes: an enormous Python organism that lives in your messaging apps, grows its own skills, and carries seven interchangeable terminal stomachs",
      "metrics": {
        "hooks": "37 (+8 gateway)",
        "language": "Python core + TS UIs",
        "providers": "~37 first-class + models.dev (109+)",
        "sandbox": "None (kernel); 7 terminal backends + Tirith scanner",
        "size": "~2.4M LOC (1.8M Py + 570K TS)",
        "subagents": "delegate_task + kanban swarm in git worktrees",
        "tools": "96",
        "ui": "~30 messaging platforms, TUI, desktop, web, ACP"
      },
      "metricsNum": {
        "hooks": 37,
        "locK": 2400,
        "providers": {
          "n": 109,
          "open": false
        },
        "tools": 96
      },
      "name": "Hermes",
      "provenance": {
        "date": "Aug 2026",
        "method": "source",
        "ref": "2eaa863"
      }
    },
    {
      "bodyplan": {
        "aperture": "normal",
        "armor": 0,
        "mass": 0.15,
        "tether": 0.2
      },
      "color": "#fb7185",
      "id": "kimi",
      "identity": "An anime-souled axolotl: a mid-sized async Python body with a genuinely unique organ — a Steins;Gate time machine (D-Mail) that lets the brain send messages back to earlier checkpoints of its own conversation.",
      "metrics": {
        "hooks": "13",
        "language": "Python 3.12+ asyncio",
        "providers": "6 types + any OpenAI-compatible",
        "sandbox": "None — approval only",
        "size": "~52K LOC Py core (+~40K TS)",
        "subagents": "YAML agent types, resumable persisted instances",
        "tools": "19",
        "ui": "Shell, print, ACP, wire, web app, visualizer"
      },
      "metricsNum": {
        "hooks": 13,
        "locK": 52,
        "providers": {
          "n": 6,
          "open": true
        },
        "tools": 19
      },
      "name": "Kimi CLI",
      "provenance": {
        "date": "Aug 2026",
        "method": "source",
        "ref": "cbc15c0"
      }
    },
    {
      "bodyplan": {
        "aperture": "normal",
        "armor": 0.2,
        "mass": 0.62,
        "tether": 0.4
      },
      "color": "#fbbf24",
      "id": "omp",
      "identity": "A blue whale with opposable thumbs: a maximalist TypeScript body over a Rust in-process organ bank — enormous, omnivorous, and surprisingly fast because nothing forks.",
      "metrics": {
        "hooks": "25 (45 for extensions)",
        "language": "TypeScript (Bun) + Rust N-API",
        "providers": "64 in catalog + ~12 dialects",
        "sandbox": "None built-in; per-args approval tiers + host seam",
        "size": "~750K TS + ~210K Rust",
        "subagents": "Markdown agents, worktree isolation, delta patches",
        "tools": "32",
        "ui": "pi-tui (kitty/sixel), RPC, ACP, IRC, collab web, voice"
      },
      "metricsNum": {
        "hooks": 25,
        "locK": 960,
        "providers": {
          "n": 64,
          "open": false
        },
        "tools": 32
      },
      "name": "Oh My Pi",
      "provenance": {
        "date": "Aug 2026",
        "method": "source",
        "ref": "160ed43"
      }
    },
    {
      "bodyplan": {
        "aperture": "normal",
        "armor": 0.3,
        "mass": 0.55,
        "tether": 0.3
      },
      "color": "#818cf8",
      "id": "opencode",
      "identity": "a blue whale: enormous, highly organized, every organ over-developed — a 30-package Effect-TS organism where the agent loop is one small chamber of a client-server, event-sourced, multi-surface platform",
      "metrics": {
        "hooks": "21",
        "language": "TypeScript (Bun, Effect-TS)",
        "providers": "75+ via models.dev, 5 wire protocols",
        "sandbox": "None; tree-sitter permission engine",
        "size": "~667K LOC TS",
        "subagents": "Child sessions, 7 native agents, resumable",
        "tools": "17",
        "ui": "SolidJS TUI, desktop, web, console, VS Code, Slack, GitHub bot"
      },
      "metricsNum": {
        "hooks": 21,
        "locK": 667,
        "providers": {
          "n": 75,
          "open": false
        },
        "tools": 17
      },
      "name": "OpenCode",
      "provenance": {
        "date": "Aug 2026",
        "method": "source",
        "ref": "03bba46"
      }
    },
    {
      "bodyplan": {
        "aperture": "small",
        "armor": 0,
        "mass": 0.3,
        "tether": 1
      },
      "color": "#a78bfa",
      "id": "pi",
      "identity": "An octopus: small hard core, no shell, and a nervous system so distributed that most of its organs (permissions, subagents, plan mode, MCP) are grown on demand as TypeScript extensions.",
      "metrics": {
        "hooks": "34",
        "language": "TypeScript (Node ESM / Bun binaries)",
        "providers": "~40 built-in",
        "sandbox": "None; Project Trust gates loading",
        "size": "~146K LOC TS",
        "subagents": "None built-in (example extension)",
        "tools": "7",
        "ui": "pi-tui, print, JSON, RPC, HTML export"
      },
      "metricsNum": {
        "hooks": 34,
        "locK": 146,
        "providers": {
          "n": 40,
          "open": false
        },
        "tools": 7
      },
      "name": "Pi",
      "provenance": {
        "date": "Aug 2026",
        "method": "source",
        "ref": "460191c"
      }
    }
  ],
  "organs": [
    {
      "analysis": "Codex has the strongest conventional skeleton — a 135-crate Rust workspace with an armored single binary that morphs personalities by arg0 — a trick Grok convergently reinvented (its binary re-execs as mermaid-rasterizer and voice-capture children) while adding a runtime shape nobody else has: one leader daemon per machine multiplexing every client over ACP through a Unix socket. OpenCode's Effect-TS service graph remains the most *architecturally* rigorous. Three evolutionary strategies diverge here: monolith-in-a-binary (Claude Code, Codex, Grok), plugin-swarm with no privileged core (dsh, and Pi's runtime-loaded TS), and native-code-in-process (Oh My Pi's Rust organ bank, Claude Code's NAPI addons). Hermes takes the opposite bet from everyone: an enormous interpreted monolith whose skeleton is barely load-bearing, distributed as a managed Python environment.",
      "anchor2d": "o-skeleton",
      "anchorMd": "#31-skeleton--code-structure-and-packaging",
      "emoji": "🦴",
      "id": "skeleton",
      "metaphor": "code structure and packaging",
      "name": "Skeleton"
    },
    {
      "analysis": "The four exceptional hearts earn it in different ways: Hermes on failover engineering (nine continue-paths, empirically A/B-tested interrupt handling), Oh My Pi on mid-stream reflexes, Kimi on the frankly unique D-Mail time machine, and Grok on steering discipline — four explicit interjection safe points where steering becomes a synthetic user message and never cancels a turn. Mid-generation intervention is no longer Oh My Pi's alone: TTSR pattern-matches the live token stream client-side, while Grok's doom-loop check is the mirror image — signaled by the *provider* mid-SSE, aborting the response and resampling with the partial output replayed. The divergence is between hearts that treat the loop as a resilience problem (Hermes, Codex retries) and hearts that treat it as a control-flow problem (dsh's interceptable waterfalls, Pi's steering queues). Doom-loop breakers appear independently in four bodies — OpenCode's permission escalation, Kimi's escalating reminders with force-stop at 12, Oh My Pi's abort-reasons, and Grok's batch-signature stationarity stops — suggesting convergent evolution against the same pathology.",
      "anchor2d": "o-heart",
      "anchorMd": "#32-heart--the-agent-loop",
      "emoji": "🫀",
      "id": "heart",
      "metaphor": "the agent loop",
      "name": "Heart"
    },
    {
      "analysis": "This is the most competitive organ in the field — six of nine are exceptional. Claude Code's apparatus is the most *complete* (every threshold computed from the live model, plus invisible GC), but Oh My Pi's five-method ladder is the most *diverse*, and its snapcompact — archiving history as bitmaps for a vision model to re-read — is the strangest adaptation anywhere in these dissections. The clear evolutionary split is compaction ownership: local-only summarizers (Claude Code, dsh, Grok, Kimi, OpenCode, Pi) versus bodies that delegate breathing to the provider's server with a local fallback (Codex, Hermes, Oh My Pi). Speculation evolved twice — Oh My Pi pre-arms its ladder below threshold, and Grok's prefire burns a whole background LLM pass early so the blocking compaction only prefills the tail; Grok alone also archives the verbatim history to grep-able segments the successor model is instructed to search. Codex is still alone in giving the *model* breathing tools to check its own remaining context and roll over to a fresh window.",
      "anchor2d": "o-lungs",
      "anchorMd": "#33-lungs--context-management-and-compaction",
      "emoji": "🫁",
      "id": "lungs",
      "metaphor": "context management and compaction",
      "name": "Lungs"
    },
    {
      "analysis": "The only organ where nobody is exceptional and nobody is weak — the field has converged on the same two reflexes: spill-don't-amputate (Claude Code, dsh, Grok, OpenCode, and Pi all persist oversized output to disk with a locator) and bounded previews. Where they diverge sharply is secret hygiene: Oh My Pi's HMAC round-trip obfuscation and Codex's spawn-time env scrubbing are proactive, Hermes redacts at every egress boundary, Claude Code and Pi explicitly have no content-level redaction and delegate the problem to other organs — and Grok occupies a stranger middle: a real redaction engine exists but is consumed only by telemetry, leaving the model path bare. Kimi is the only one whose liver doubles as an anti-repetition circuit breaker.",
      "anchor2d": "o-liver",
      "anchorMd": "#34-liver--detoxifying-tool-output",
      "emoji": "🧪",
      "id": "liver",
      "metaphor": "detoxifying tool output",
      "name": "Liver"
    },
    {
      "analysis": "Tool counts span an order of magnitude — Pi's 7 to Hermes' 96 — and the count *is* the philosophy. Codex and Pi bet on shell fluency; Hermes and dsh bet on a tool for everything; Claude Code and Oh My Pi sit in a rich middle where the tools themselves are deep (Oh My Pi's DAP debugger and hashline patches make it the strongest single pair of hands for code surgery — and hashline is no longer unique: Grok ships its own LINE:HASH anchor family). Grok's registry is the strangest hands finding in the field: five namespaces holding competing implementations of the same capabilities — it doesn't just imitate rivals' tools, it *contains* them, verbatim Codex and OpenCode source selectable per config, a tool-design A/B harness running in production. The most significant convergence is code mode: four bodies (Codex, dsh, Hermes, OpenCode) independently evolved a way to collapse tool-call chains into model-written programs, each with a different containment strategy (V8 isolate, guarded re-entry, Unix-socket RPC, hand-written AST interpreter).",
      "anchor2d": "o-hands",
      "anchorMd": "#35-hands--the-tool-suite",
      "emoji": "✋",
      "id": "hands",
      "metaphor": "the tool suite",
      "name": "Hands"
    },
    {
      "analysis": "No harness grades exceptional here, and none feeds its model a semantic index of the repo — every brain still does code understanding grep-shaped, which remains the field's most striking shared absence. Grok is the near-miss that proves the rule: it builds a live, incrementally-fresh tree-sitter symbol graph (go-to-def, references), then reserves it for IDEs — no tool lets the model query it. Oh My Pi has the widest gullet (SQLite databases and tarballs through the same read tool), Hermes the most resilient web intake (seven-provider fallback), and Claude Code the most self-referential (grepping its own past transcripts as a food source). Codex and Pi are deliberately thin-mouthed by philosophy, which is why they hold the only \"basic\" grades: they eat through their hands.",
      "anchor2d": "o-digestive",
      "anchorMd": "#36-digestive--ingesting-files-repos-and-the-web",
      "emoji": "🍽️",
      "id": "digestive",
      "metaphor": "ingesting files, repos, and the web",
      "name": "Digestive"
    },
    {
      "analysis": "The most philosophically divided organ. One camp treats hooks as external automation points for users (Claude Code, Codex, Kimi — shell commands with JSON stdin); the other makes the event system the harness's own internal skeleton (dsh's waterfalls, OpenCode's event-sourcing, Pi's interceptors). dsh's is the strongest as pure nervous tissue — 59 typed events with a CI-verified wiring diagram — but Claude Code and Codex pioneered the oddest adaptation: hooks whose *handler is itself an LLM or subagent*. A remarkable ecosystem signal: four independent bodies (dsh, Hermes, Codex-via-\"Claude-style\" naming, and Grok — whose macro table bakes Claude and Cursor wire aliases into the event type itself) ship compatibility layers for Claude Code's hook format, making it the field's de facto reflex vocabulary.",
      "anchor2d": "o-nervous",
      "anchorMd": "#37-nervous--events-and-hooks",
      "emoji": "⚡",
      "id": "nervous",
      "metaphor": "events and hooks",
      "name": "Nervous"
    },
    {
      "analysis": "The starkest split in the entire dissection. Four bodies have real kernel-level immune systems (Codex on all three OSes plus a network MITM proxy — still the deepest organ in any harness; dsh on three including a rare genuine Windows sandbox; Claude Code and Grok on two — Grok alone refusing to start at all when its sandbox protections fail to apply), while the other five have none at all and defend with approval prompts, pattern matching, and delegation to containers. The frontier adaptation is LLM-adjudicated immunity, evolved three times: Codex's fail-closed Guardian reviewer, Hermes' smart-approval auxiliary model, and Grok's auto-mode classifier — fed only a closed enum of harness-owned static strings, so no attacker-controlled byte ever reaches the judge. Kimi and Pi hold the honest low ground — both *document* their lack of containment rather than simulating one, with Pi arguing a partial sandbox is a misleading boundary.",
      "anchor2d": "o-immune",
      "anchorMd": "#38-immune--permissions-and-sandboxing",
      "emoji": "🛡️",
      "id": "immune",
      "metaphor": "permissions and sandboxing",
      "name": "Immune"
    },
    {
      "analysis": "Session persistence is universal; *learning* is the differentiator. Five bodies close the loop from experience to durable knowledge — Codex's leased-job pipeline is the most industrial, Hermes' skill-writing-plus-curator the most organism-like, Claude Code's curated MEMORY.md the most established, Oh My Pi's autolearn the most integrated with its skills DNA, and Grok's \"dream\" the most self-consuming: the session's own model rewrites MEMORY.md and then deletes the logs it fed on (though the organ ships disabled by default) — while dsh, Kimi, Pi, and OpenCode deliberately stop at replayable transcripts. The second axis is time travel: checkpointed revert evolved independently in Claude Code (/rewind), Kimi (D-Mail), OpenCode (shadow-git snapshots), Oh My Pi (checkpoint/rewind tools), and Grok (per-prompt file snapshots), each with a different substrate. Oh My Pi is no longer alone in reading competitors' brains: Grok lists Claude Code's and Codex's session stores too, but resumes them via a bundled skill instead of a parser.",
      "anchor2d": "o-memory",
      "anchorMd": "#39-memory--persistence-and-learning",
      "emoji": "💾",
      "id": "memory",
      "metaphor": "persistence and learning",
      "name": "Memory"
    },
    {
      "analysis": "Three bodies have evolved past parent→child into genuine societies: Claude Code's native agent teams with peer messaging, Hermes' kanban swarm with heartbeats and crash-recovery accounting, and dsh's provider-seam approach whose most audacious move is mounting *competing products* as its own offspring. Grok earns its grade a fourth way — not a society but a choreography: a deliberately flat depth-1 brood whose multi-agent runs are journal-replayed Rhai programs, deterministic and resumable, where nondeterminism is a hard error. Codex reproduces mostly inward — its guardians, awaiters, and memory consolidators are internal organs implemented as agents. Pi's vestigial grade is a thesis, not a failure: keep the core single-agent, let orchestration live in user space. The common convergent trait everywhere else is resumability — Kimi, OpenCode, Oh My Pi, and Grok all made children persistent conversations rather than fire-and-forget calls.",
      "anchor2d": "o-repro",
      "anchorMd": "#310-reproductive--subagents-and-swarms",
      "emoji": "🐣",
      "id": "reproductive",
      "metaphor": "subagents and swarms",
      "name": "Reproductive"
    },
    {
      "analysis": "Provider strategy is the clearest fault line: Claude Code (Claude-only) and Codex (Responses-only) are monogamous by design, while Hermes, Oh My Pi, OpenCode, and Pi are radically polygamous (37–75+ providers), with two of them (Hermes, OpenCode) outsourcing the provider database itself to the community-run models.dev. Grok splits the difference: 2 built-in models, but three wire protocols — including Anthropic Messages — and any OpenAI-compatible endpoint by pure config. Oh My Pi's dialect layer is the most consequential single adaptation — it extends the entire tool-using body plan to models that lack function calling. On the config side, dsh is the purest organism (config *is* the body plan), and the enterprise glands Codex and Claude Code grew now have a deeper rival: Grok's Ed25519-signed, principal-bound, fail-closed policy envelope plus macOS MDM is the heaviest endocrine armor in the field.",
      "anchor2d": "o-endocrine",
      "anchorMd": "#311-endocrine--configuration-and-provider-abstraction",
      "emoji": "🎛️",
      "id": "endocrine",
      "metaphor": "configuration and provider abstraction",
      "name": "Endocrine"
    },
    {
      "analysis": "Hermes has the widest skin by an enormous margin — no other body lives in messaging apps at all, let alone ~30 of them — while OpenCode has the most *architecturally* coherent skin (every surface a client of one server API). Three harnesses (Pi, Oh My Pi, OpenCode) considered existing TUI frameworks inadequate and wrote their own renderers; Grok stopped halfway, forking ratatui companions so its TUI writes into the terminal's native scrollback instead of an alternate screen. The quiet convergence is ACP: six bodies (Hermes, Kimi, Oh My Pi, OpenCode, dsh, Grok — plus Pi via RPC-adjacent modes) expose editor-embeddable protocol surfaces, signaling that \"the terminal\" is no longer assumed to be the primary habitat — and Grok goes furthest, making ACP its *internal* leader-IPC protocol rather than just an editor door.",
      "anchor2d": "o-skin",
      "anchorMd": "#312-skin--ui-surfaces",
      "emoji": "🎨",
      "id": "skin",
      "metaphor": "UI surfaces",
      "name": "Skin"
    },
    {
      "analysis": "Still among the most evolved organs across the field — six of nine exceptional, now tied with the lungs — and the one where the ecosystem visibly interbreeds: SKILL.md/agentskills.io is now a cross-species genetic code (implemented by eight of nine; Kimi and Grok even read skills out of rivals' home directories). The frontier is self-modification: dsh's cordis_* tools and Hermes' agent-authored skill lifecycle both let the organism rewrite its own genome mid-life, in sandboxed and audited ways. Pi is the lone MCP refusenik, with a written defense; Codex and Hermes alone run MCP in both directions (Grok is deliberately client-only — no server mode, no SDK). The deferred-tool-search pattern (Claude Code's ToolSearch, Codex's BM25 tool_search, Grok's search_tool/use_tool gateway over the MCP catalog) is a thrice-evolved answer to the same disease: tool-schema context bloat.",
      "anchor2d": "o-dna",
      "anchorMd": "#313-dna--extensibility",
      "emoji": "🧬",
      "id": "dna",
      "metaphor": "extensibility",
      "name": "DNA"
    }
  ],
  "standouts": {
    "digestive": {
      "claude": "The harness's own JSONL transcript archive is exposed as a searchable corpus — the agent can eat its own history",
      "codex": "The absence is the design: zero dedicated ingestion tools while competitors ship read/grep/glob suites",
      "dsh": "Pointing ctx.fs and ctx.subprocess at E2B moves read/write/grep/bash/LSP to a remote Linux world with zero tool forks",
      "grok": "The harness indexes far more than the brain may eat — a live symbol graph of the repo sits in memory that the model cannot query, while the model gets ripgrep and line-numbered reads",
      "hermes": "Graceful-degradation search: seven providers falling all the way to free DuckDuckGo, so web ingestion works with zero API keys",
      "kimi": "Self-provisioning ripgrep: Grep downloads and installs its own platform binary on demand",
      "omp": "Uniform ingestion: PDFs, SQLite files, tarballs, and arxiv URLs all flow through the same `read` tool with the same anchor semantics",
      "opencode": "Websearch A/B tests two backends deterministically by session-ID checksum",
      "pi": "Non-vision models get a graceful degradation note instead of an error when reading an image"
    },
    "dna": {
      "claude": "Deferred MCP tool loading with in-band ToolSearch — tool schemas become a searchable index instead of a context tax",
      "codex": "Deferred tools + BM25 tool_search keep the model-visible list small while the ecosystem stays large",
      "dsh": "The model can define and mount new plugins into the very runtime running it — sandboxed, audited self-modification",
      "grok": "Deliberate cross-species gene reading as a product strategy — a 12-cell config-compat matrix (claude/codex/cursor × agents/hooks/mcps/rules/skills), per-vendor per-surface, shipped as a first-class table",
      "hermes": "Skills as reproductive DNA: agent-authored, hub-syncable, audited on install, usage-tracked, curated by a background model",
      "kimi": "Flow skills: a mermaid/D2 flowchart in a skill file compiles into an executable control-flow graph the LLM walks",
      "omp": "Layered extensibility with a compatibility conscience: legacy pi plugins, Claude-style skills, and its own API load side by side",
      "opencode": "Code mode: a hand-written confined JS interpreter (acorn AST, zero eval) turns the MCP catalog into a scriptable API",
      "pi": "~78 in-tree example extensions form the de facto standard library — plan mode, sandboxes, even Doom as user-space code"
    },
    "endocrine": {
      "claude": "Server-side endocrine control: dozens of tengu_* gates let Anthropic switch organs on or off remotely per org",
      "codex": "Enterprise glands most harnesses lack: MDM domains and cloud-delivered config bundles as first-class layers",
      "dsh": "There are no feature flags — every capability toggle is a patch row in the same YAML algebra",
      "grok": "Cryptographically signed, principal-bound, fail-closed enterprise policy — an Ed25519-signed envelope makes config tampering a signature failure, not a merge surprise",
      "hermes": "models.dev as the provider database — any new provider is mostly data, not code",
      "kimi": "Managed platform providers: OAuth login auto-populates and refreshes the models map",
      "omp": "The dialect system: in-band tool-calling prompts give open models without function-calling the same full tool surface",
      "opencode": "A protocol-level in-house LLM client behind the same seam as the AI SDK",
      "pi": "Compile-time model catalog: typed model/pricing data for every provider, hydrated by CI scripts"
    },
    "hands": {
      "claude": "28 built-in tools — the largest *native* suite of the binary-shipped harnesses — with feature-gated swap-ins rather than a static list",
      "codex": "Code Mode: the model restricted to exec + wait, writing JavaScript that calls every other tool inside a sandboxed V8 isolate",
      "dsh": "Code mode collapses the whole suite into one run_code transport plus a generated per-language SDK, sub-calls still guarded",
      "grok": "A tool-design A/B harness shipped in production — four implementations of \"edit a file\" in one registry, with rivals' tools ported verbatim under Apache §4(b) notices",
      "hermes": "execute_code (Programmatic Tool Calling): a Python script calls Hermes tools over Unix-socket RPC — intermediate results never enter context, and those turns refund the iteration budget",
      "kimi": "An agent's hands are a declarative, subsettable YAML manifest rather than code",
      "omp": "Hashline: patches that fail loudly on stale context, wrapped in a grammar tolerant of LLM sloppiness",
      "opencode": "Tree-sitter-parsed shell (bash + powershell WASM grammars) drives the permission engine",
      "pi": "Batched multi-edit where all edits anchor to the original file, forbidding overlapping/incremental edit bugs"
    },
    "heart": {
      "claude": "Automatic max-output-tokens recovery: a truncated turn self-heals with a \"Continue from where you left off\" prompt",
      "codex": "Pre-warmed client sessions: the model connection opens during startup so the first turn's TTFT skips connection setup",
      "dsh": "Runtime invariant that anything model-visible is reconstructable from the append-only session log — asserted, not aspirational",
      "grok": "The provider itself emits loop-detection signals into the SSE stream, and the harness kills the response *mid-generation* and resamples — the field's only server-driven mid-stream reflex",
      "hermes": "Pluggable transform_api_error_classification hook: provider plugins own their error quirks before the built-in failover pipeline runs",
      "kimi": "BackToTheFuture/D-Mail: the agent time-travels — reverts context to checkpoint N and continues with a note from \"your future self\"",
      "omp": "TTSR: user rules pattern-match the live token stream, abort it, inject the rule as a reminder, and re-ask the model",
      "opencode": "Doom-loop detection: three identical consecutive tool calls escalate to a permission ask instead of silently burning tokens",
      "pi": "A length-truncated assistant message fails every tool call in it — a guard against executing salvaged, silently incomplete JSON args"
    },
    "immune": {
      "claude": "A 15-heuristic shell-injection analyzer (IFS abuse, /proc/environ reads, obfuscated flags) runs before any Bash permission decision",
      "codex": "Guardian: an LLM adjudicating another LLM's permission requests, returning strict JSON allow/deny, failing closed",
      "dsh": "A fail-closed native Landlock launcher and a genuine Windows restricted-token sandbox — Windows confinement most rivals lack",
      "grok": "The harness sandboxes *itself* against self-modification — hook-write-deny treats \"the agent installs a hook that runs outside the sandbox\" as the attack, and refuses to start without that guarantee",
      "hermes": "Threat patterns anchor on C2-specific vocabulary rather than \"bossy English\", with blocking only where the user can intervene",
      "kimi": "The subagent rejection message instructs a denied subagent not to \"bypass this restriction through indirect means\" — social-contract defense",
      "omp": "Function-valued approval tiers: a tool's risk tier is computed from its actual arguments at call time",
      "opencode": "Session-wide reject cascade: denying one permission auto-rejects every pending request — one \"no\" stops the whole burst",
      "pi": "Trust guards what gets LOADED, not what the model DOES — a deliberate inversion, defended in writing"
    },
    "liver": {
      "claude": "Tool-result overflow spills to a file — detox by offloading to disk rather than amputation",
      "codex": "Env-var detox at spawn time: env_clear() plus allowlist before the model's shell ever runs",
      "dsh": "Spill-over-truncate: oversized output is never destroyed, and a spill failure can never convert a successful tool call into an error",
      "grok": "Truncation is never a dead end — every spill names its file and tells the model, in the tool result, which tool fits the payload's *shape*",
      "hermes": "The .env blocklist is imported by the redactor from file_safety so the two defenses cannot drift",
      "kimi": "Three-stage escalating repeat-call reminders ending in a hard turn force-stop — a mechanical anti-doom-loop circuit breaker",
      "omp": "Round-trip secret obfuscation: providers only ever see keyed HMAC placeholders for your credentials",
      "opencode": "The spill hint tells agents with the task tool to delegate inspection to the explore subagent — \"do NOT read it yourself\"",
      "pi": "Truncated bash output spills the complete transcript to a temp file, so nothing is irrecoverably lost"
    },
    "lungs": {
      "claude": "Dual-mode breathing: invisible microcompaction plus threshold-triggered full summarization",
      "codex": "Server-side compaction: the provider compacts the thread on its side — no other major harness offloads compaction to the API",
      "dsh": "Compaction is replayable history: the summary literally shadows its source nodes with recorded sourceEventSeqs",
      "grok": "Prefire: at threshold−10% a background pass speculatively summarizes ~95% of history, so crossing the 85% line takes one short tail-prefill instead of a full-history pass",
      "hermes": "Hybrid compaction ownership: server-side native compaction clamped to fire first, local LLM summarizer armed as fallback",
      "kimi": "The /btw side-channel advertises the full toolset (then denies every call) purely to keep the prompt cache warm",
      "omp": "Snapcompact: compressing text through the model's eyes instead of an LLM summarize call",
      "opencode": "Budgeted tail preservation with turn-splitting, plus pruning as a cheaper first line of defense",
      "pi": "Cache-waste accounting: every prompt-cache miss is quantified in tokens and dollars and reported to the user"
    },
    "memory": {
      "claude": "Three-layer persistence: checkpointed file rewind, autonomous curated MEMORY.md, and templated session-memory",
      "codex": "Memory as a leased distributed job system, consolidated by a sub-agent working over a git diff of the memory workspace",
      "dsh": "The invariant that model-visible equals logged makes any fork provably faithful",
      "grok": "Cross-tool resume is delegated to the model as a skill instead of an importer — no transcript parser to keep in sync with Anthropic or OpenAI, ever",
      "hermes": "The closed learning loop: the agent writes its own skills, a background curator maintains them, and FTS5 makes past conversations queryable memory",
      "kimi": "Checkpoint records embedded in the context JSONL make history revert a first-class primitive",
      "omp": "Reads competitors' brains: imports Claude Code and Codex session files directly",
      "opencode": "A shadow git repo (separate --git-dir) snapshots every step — revert without touching the user's real git history",
      "pi": "In-file tree branching: forks live inside the same JSONL file as parent links instead of copied files"
    },
    "nervous": {
      "claude": "Hooks are not just shell scripts: an LLM or a full subagent can adjudicate a lifecycle event",
      "codex": "A hook can be an MCP tool call, a prompt, or a whole sub-agent",
      "dsh": "Drop-in compatibility bridges run existing Claude Code and Codex hook configs on dsh's own waterfalls",
      "grok": "One macro table is the sole source of truth for every hook event's name, aliases, and semantics — adding an event is one row, and the compatibility alias list is part of the type",
      "hermes": "The shell-hook protocol accepts both Hermes-canonical and Claude-Code-style directive JSON — existing Claude Code and Cursor hooks are drop-in reusable",
      "kimi": "The internal event bus IS the external protocol: the same messages drive the TUI, disk replay, and embedders",
      "omp": "Hooks can return modified messages and modified tool results — a mutation pipeline, not just a listener",
      "opencode": "Durable events double as an event-sourcing log — sessions replayable and syncable across devices with single-writer total order",
      "pi": "Hooks reach the HTTP layer — extensions rewrite the raw provider payload, which is how custom providers are built"
    },
    "reproductive": {
      "claude": "Agent teams as a native organ: peer messaging and teammate-idle hooks, beyond every rival's parent→child-only model",
      "codex": "The \"awaiter\" role: a deterministic polling drone whose whole system prompt is rules for waiting — division of labor down to patience itself",
      "dsh": "Claude Code and Codex mounted as interchangeable subagent providers — the org chart can contain rival products",
      "grok": "Orchestration is a deterministic, journal-replayed program, not a prompt — Temporal-style durable execution where the model proposes work but the harness owns control flow",
      "hermes": "Two reproduction modes: in-process delegation and an out-of-process kanban swarm with crash-recovery accounting",
      "kimi": "Resumable persisted subagents: a parent can re-open a conversation with a previous child",
      "omp": "Worktree-isolated subagents hand back delta patches instead of mutating the shared checkout",
      "opencode": "Resumable subagents plus mid-flight promotion of a foreground task to background",
      "pi": "Subagents-as-an-example: full orchestration exists in-tree, but only as copyable user-space code"
    },
    "skeleton": {
      "claude": "Ships ripgrep and a file-indexer as in-process NAPI modules — search never forks a process",
      "codex": "Busybox-style arg0 dispatch: one hardened binary re-execs itself as apply_patch or the Linux sandbox helper",
      "dsh": "Boot-time composition from patch layers: any shipped row, including the agent loop, is replaceable by a user YAML patch",
      "grok": "ACP is not just an editor surface — it is the harness's *internal* wire protocol, multiplexed by a per-machine leader daemon over a Unix socket",
      "hermes": "bash into ~/.hermes",
      "kimi": "kaos: every file/shell tool runs through an async VFS/process layer that is remotable by construction (local or SSH)",
      "omp": "The \"no fork-exec\" doctrine: bash, ripgrep, sed, jq, fd all statically linked into the agent process",
      "opencode": "Effect-TS services are the skeleton itself — typed effects, scoped resources, fiber interruption for free",
      "pi": "Dual distribution: npm package whose extension layer executes user TS in-process, plus compiled binaries from the same tree"
    },
    "skin": {
      "claude": "One control-plane protocol (control_request/response) serves SDK embedding, IDE surfaces, and cloud teleport alike",
      "codex": "One engine, five skins",
      "dsh": "The UI obeys the same ontology as the backend: a settings card is added exactly the way a tool is",
      "grok": "The TUI lives in your terminal's real scrollback — Grok Build prints history the way a shell does, instead of owning an alternate screen",
      "hermes": "~30 platform surfaces from one gateway — genuinely messaging-native, not a chat bolt-on",
      "kimi": "A bundled self-hosted web app shipped inside a terminal CLI, sharing session storage with the shell",
      "omp": "Terminal images done natively — bitmaps, diagrams, screenshots render inline from the Rust addon",
      "opencode": "A SolidJS reactive renderer targeting the terminal — TUI, web, and desktop share one component philosophy and one server API",
      "pi": "A published TUI library whose components extensions can replace wholesale — even games ship as examples"
    }
  },
  "turn": {
    "immune": {
      "claude": "kernel",
      "codex": "kernel",
      "dsh": "kernel",
      "grok": "kernel",
      "hermes": "approval",
      "kimi": "approval",
      "omp": "approval",
      "opencode": "approval",
      "pi": "trust"
    },
    "liver": {
      "claude": "spill",
      "codex": "redact",
      "dsh": "spill",
      "grok": "spill",
      "hermes": "redact",
      "kimi": "breaker",
      "omp": "hmac",
      "opencode": "spill",
      "pi": "spill"
    },
    "lungs": {
      "claude": "local",
      "codex": "server",
      "dsh": "local",
      "grok": "local",
      "hermes": "server",
      "kimi": "local",
      "omp": "snapcompact",
      "opencode": "local",
      "pi": "local"
    },
    "memory": {
      "claude": "learning",
      "codex": "learning",
      "dsh": "transcript",
      "grok": "learning",
      "hermes": "learning",
      "kimi": "transcript",
      "omp": "learning",
      "opencode": "transcript",
      "pi": "transcript"
    }
  }
};

export default DATA;

// Lookup maps — built at import time (no duplication in the file). Arrays above stay the
// canonical ORDER (organ order is load-bearing for currentPose()); these are for access.
export const byHarness = Object.fromEntries(DATA.harnesses.map((h) => [h.id, h]));
export const byOrgan = Object.fromEntries(DATA.organs.map((o) => [o.id, o]));
DATA.byHarness = byHarness;
DATA.byOrgan = byOrgan;
