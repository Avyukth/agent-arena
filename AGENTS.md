# AGENTS.md — swarm law for this repository

Five agents build `anatomy3d.html` concurrently, each in its **own git worktree**, coordinated
by an orchestrator. This file is the law that keeps that safe. Read it with
`BUILD-NOTES-3D.md` (how the code must be written) before touching anything.

---

## 1. Branch model

- Integration branch: **`feat/anatomy3d`**. All Phase-0 artifacts live there.
- Each pane works in its own worktree on `ntm/agent-arena--anatomy3d/<pane>`, forked from
  `feat/anatomy3d` after Phase 0.
- The **orchestrator alone** merges pane branches into `feat/anatomy3d` (`--no-ff`) at each
  gate, tests the integration checkout, then fast-forwards each pane worktree onto the merge
  so everyone sees everyone's landed work.
- **`main` is production.** It is served by GitHub Pages at agent.mouchak.ai. It moves only
  via the human-approved wrap step, never by an agent. Pane worktrees are configured with
  `git remote set-url --push origin no_push` — **no pane can push, ever.**

## 2. File ownership (single-owner; never edit another agent's file)

| Owner | Files |
|---|---|
| **cod-A** | `js/scene.js` |
| **cod-B** | `anatomy3d.html` |
| **cod-C** | `js/organs.js` |
| **cod-D** | `js/life.js`, `js/tour.js` |
| **cod-E** | `js/panel.js` |
| orchestrator | `vendor/`, `tools/`, `tests/`, `js/diff.js`, `share/`, `og/`, `BUILD-NOTES-3D.md`, `AGENTS.md`, `ANATOMY.md`, `js/data.js` (generated) |
| shared, Phase 4 only | `index.html`, `anatomy.html` — cod-B's nav change lands **first**, as its own commit; the orchestrator's polish pass runs strictly after |

`js/data.js` is **generated**. Run `node tools/gen-data.mjs` to refresh it; never hand-edit it,
and never edit `tools/` — a data bug is a rework order to the orchestrator.

If you believe you need to change a file you do not own — including any signature in
`js/scene.js`'s frozen contract or `js/diff.js` — **stop and report it**. The orchestrator
makes the change and re-issues the ACK. Do not work around it.

## 3. The add-by-path law

```bash
git add js/organs.js            # ✅ explicit paths inside your column
git add -A                      # ❌ FORBIDDEN
git add .                       # ❌ FORBIDDEN
git commit -a                   # ❌ FORBIDDEN
rm .git/index.lock              # ❌ FORBIDDEN
```

A commit whose `--stat` lists a file outside your column is reverted by the orchestrator.
Worktrees make cross-pane contamination unlikely; this law makes it impossible.

## 4. Commit policy

- Commit **small and often** on your own branch — at least one commit per subtask:
  `feat(3d): <subtask> — <what changed>`.
- Mark phase completion with a marker commit: `feat(3d): phase N — done (<pane>)`.
- Commit **before** reporting done. A claim without a commit is not done.
- Never amend or rebase another pane's commits.

## 5. Verification and honest credit

- **No pane closes a gate.** You report done; the orchestrator merges, runs
  `node tools/check.mjs all`, reviews screenshots, and decides.
- Evidence beats assertion. "It works" is not a report; "`check.mjs determinism` green,
  screenshot at 1440 attached, console clean" is.
- If something is broken or you had to deviate, **say so in your report**. A known gap costs
  one rework order; a hidden one costs a whole gate cycle and the trust of the run.
- Do not mark work complete because you ran out of ideas. Report the blocker instead.
- `tests/golden/` may only be re-blessed by the orchestrator after a reviewed diff.

## 6. Runtime laws (summary — full text in BUILD-NOTES-3D.md)

- The scene is a **pure function of `(state, t)`**. No hidden clocks
  (`THREE.Clock`/`performance.now`/`Date.now`) and no `Math.random` in scene code — use the
  seeded RNG. This is checked mechanically at every gate.
- **No network at runtime.** No CDN imports, no `fetch` to third parties. Page allow-list:
  `fonts.googleapis.com`, `fonts.gstatic.com`, `googletagmanager.com`. three.js is vendored —
  never install or fetch it yourself.
- Do not add dependencies. No npm packages, no build step. Plain ES modules only.
- Labels are DOM, never canvas text. `OutputPass` last in the post chain.
  `renderer.setSize(w,h,false)`.

## 7. Beads and coordination

The bead graph (`.beads/`) is the **orchestrator's** — panes do not run `br` and do not edit
`.beads/`. Your task arrives as a marching order containing everything you need. Report
progress and blockers back through that channel.

## 8. Local checks before you report done

```bash
cd <your worktree>
python3 -m http.server 8765          # then open http://localhost:8765/anatomy3d.html
node tools/verify-data.mjs           # data intact
node tools/check.mjs determinism     # scene purity (once the shell exists)
git log --oneline -3 && git status -s # your commits landed; tree clean
```
