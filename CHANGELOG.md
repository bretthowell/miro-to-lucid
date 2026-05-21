# Changelog

All notable changes to this project are documented here.

## [1.1.0] - pre-release

### Changed

- Bumped source metadata and package base version to `1.1.0-2026-05-21T02:20:22Z` for the post-install support-assistant release.
- Added prominent README header treatment with the same inline Miro and Lucid marks used by the local web UI header and welcome modal.
- Added a smaller Buy Me a Coffee maintenance-support button below the README fast-start prompt.
- Added top-of-README agent prompts so users can ask Claude Co-Work, Gemini, Codex, or another trusted agent to find the latest downloadable `.skill` artifact from the release page, surface concerns plainly, provide install instructions, and then invoke the installed skill.
- Added an end-of-README YAML metadata block for current source and published release facts.
- Reframe the skill as a **post-install support assistant** rather than a migration driver. The skill is invoked after the release-artifact install path documented in the project README; it does not need to teach the user to install the artifact it is already running from. Earlier 1.0.0 behavior in sandboxed harnesses had the agent try to stage source, install dependencies, and start the local server inside the sandbox — none of which can complete OAuth or surface the browser console to the user. The 1.1.0 SKILL.md leads with a browser-on-your-Mac framing, four coach-role bullets, and a state-aware setup pass.
- SKILL.md `## First Response` now uses a friendly markdown-formatted opening with bolded load-bearing terms, italicized possessives for warmth, inline markdown links to `SECURITY.md` and `references/source/docs/install.md`, and a "What are you trying to achieve?" framing rather than "What action would you like me to take?"
- SKILL.md `## State-Aware Setup` is a new section enumerating a six-step detection pass (execution mode, source root, `.env` state with presence-only inspection, prior usage, server state, version). Detection runs silently before the first user-facing message in drive mode; coach mode degrades gracefully to a brief friendly ask and the local runbook.
- SKILL.md `## Skill Scope` reframes the four coaching jobs for post-install use: start/run coaching (was "install coaching"), trust building, keeping it current, usage/modification support.
- SKILL.md `## Source Location` now leads with the bundled snapshot (`references/source/`) as the primary path for installed users and treats a git checkout as developer/contributor mode rather than the default.
- SKILL.md `## Starting The Server` runbook is rewritten for a non-developer audience: two copy/paste-friendly Terminal commands (one-time `pip install --user -r requirements.txt` plus the helper script), explicit error-recovery prompt ("if a command fails, paste the error back"), and harness-specific install-path alternates. The previous `git clone` runbook for coach mode is removed because the user has already installed the skill.
- Build version constants bumped to `1.1.0`: `scripts/build_skill_zip.py:BASE_VERSION`, `Makefile:PACKAGE_BASE_VERSION`, SKILL.md `Version:` line.
- SKILL.md is now harness-agnostic in its prose. A new `## Execution Environments` section at the top defines two classes — drive mode (local-shell agents: Anthropic Claude Code, Anthropic Claude Desktop, OpenAI Codex CLI, Google Gemini CLI, similar local CLI/desktop agents) and coach mode (hosted-sandbox agents: Anthropic Claude Cowork, Anthropic Claude.ai with code execution, equivalent hosted offerings from other vendors) — with brand examples demoted to illustrative under each class. Inline brand references in `## State-Aware Setup` and `## Starting The Server` are generalized; install paths list Anthropic locations as known-good examples plus a `find` discovery fallback for other harnesses. `references/skill-conformance.md` notes that the `.skill` archive format originated with Anthropic but is becoming a de facto cross-vendor convention. `docs/install.md` adds a cross-vendor note at the top and broadens the sandbox callout. The `.skill` artifact itself is unchanged.
- New top-level user-facing entry point `skills/miro-to-lucid/run.py`. It self-locates via `Path(__file__).resolve()`, idempotently installs runtime dependencies via `pip install --user` (try-import-then-install; never `--upgrade`; never `sudo`), and shells `scripts/start_server.py` with the resolved project root. The user only ever names one path; everything downstream is relative to it. This replaces the prior two-command runbook (separate `pip install` + `start_server.py`) and removes the failure mode where the agent composed two paths and got one wrong. Fixes the 1.0.0/1.1.0-RC1 Cowork bug where the agent told the user to run commands using the `~/.claude/skills/...` path that did not exist on the user's Mac because the harness had installed the skill under `~/Library/Application Support/Claude/local-agent-mode-sessions/...`.
- SKILL.md `## Starting The Server` rewritten with three modes (drive / coach with write bridge / coach without write bridge). Drive mode resolves the path in place via `find` scoped to known harness roots. Coach mode WITH a write bridge (Cowork-style outputs mount) stages the in-sandbox source to a deterministic location on the user's machine — agent owns the placement, the user gets one anchor path. Coach mode WITHOUT a bridge falls back to filesystem discovery on the user's side. All three modes anchor every command on a single discovered `$SKILL_PATH` variable instead of enumerating known-good install locations.
- SKILL.md `## State-Aware Setup` coach-mode branch now includes in-sandbox source detection and write-bridge detection so the agent can decide between the staging path and the discovery fallback before composing the first response.
- SKILL.md `## First Response` formatting cues now direct the agent to render next-step options through the harness's structured-choice tool when available (rather than as a prose bullet list the user has to type back).
- SKILL.md `## Stop Or Check The Server` is rewritten to anchor on the same discovered `$SKILL_PATH` (or staged path) rather than `~/.claude/skills/...`.
- New tests in `tests/test_run_entrypoint.py` exercise `run.py`'s self-location, try-import dep check, pip install invocation shape (`--user`, no `--upgrade`, no `sudo`), and argparse defaults.
- RC3 hardens the Cowork path and first-run install path: SKILL.md now distinguishes the user's native staged path from the sandbox mount path, and `run.py` retries only PEP 668 `externally-managed-environment` failures with `--break-system-packages` while sending non-PEP-668 install failures to the documented virtualenv fallback. Two regression tests cover the retry and non-retry paths.
- RC4 adds a `chmod -R u+w` step to the SKILL.md coach-mode-WITH-bridge staging contract so the staged copy is writable end-to-end (fixes the `PermissionError` the user hit when `start_server.py` could not write `.miro-to-lucid-server.log` into a read-only Cowork-staged source directory). `start_server.py` also wraps the log-file open in a `try/except PermissionError` block that prints a clear recovery message pointing at the chmod fix and the new `## Bug Reporting And Escalation` section, rather than emitting a raw Python stack trace. A regression test covers this defensive branch.
- New SKILL.md `## Bug Reporting And Escalation` section codifies the escalation failsafe: after two or more failed fix attempts, or when the user explicitly says they are stuck, the agent offers three concrete options (file via `gh` CLI, walk the user through filing in the browser, or save a draft for later). Includes "what to include" and "what NOT to include" lists, opt-out behavior, and tone guidance. Goal is a steady stream of real-world failure reports.
- RC5 incorporates the cross-vendor compatibility review findings (`docs/development/skill-references/skill-compatibility-2026-05-20.md`) and two new Cowork-test transcripts. SKILL.md `## Starting The Server` now names the harness-provided base-directory contract per harness (`${CLAUDE_SKILL_DIR}` for Anthropic Claude Code; loading context for OpenAI Codex; activation/consent for Gemini CLI; sibling files for Copilot/Windsurf/Cline/Cursor; sandbox path for hosted-sandbox harnesses) and leads with that env var rather than going straight to `find`. The drive-mode runbook uses `${CLAUDE_SKILL_DIR}` first and `find` only as a fallback; the broad `find ~` is documented as expected to trigger a harness permission prompt the user should accept.
- RC5 collapses the previous coach-mode-WITH-bridge / coach-mode-WITHOUT-bridge split into a single `## Coach mode` section with two operational options. Option A is staging via a writable mount; Option B is user-side discovery. The bridge probe now tests all four of mkdir + write + overwrite + delete and classifies the mount as full read-write, `bindfs`-style restricted-write (creates / writes / overwrites work but `rm` fails; this is what Anthropic Claude Cowork's outputs surfaces), or delivery-only (e.g., OpenAI hosted shell's `/mnt/data`). Cowork's bindfs case is documented with the exact operational quirks the agent must respect (no `cp -R`, no `chmod -R`, accept that PID-file cleanup fails on shutdown) — discovered empirically by a Cowork-instance agent during local test and now in the skill itself.
- RC5 adds a sandbox-path validation step in coach-mode Option B: if the path the user pastes back contains `/sessions/`, `/workspace/`, `/mnt/`, `/tmp/`, or `/home/sandbox/`, treat it as the sandbox path (probably pasted accidentally from chat into the agent's context) and ask the user to re-run the `find` in Terminal on their Mac. Catches the exact failure mode that broke 1.0.0 in Cowork.
- RC5 acknowledges the `pip install --user` vs. venv trade-off explicitly in `run.py`'s `install_runtime_deps` docstring and in SKILL.md `## Starting The Server` "Across all three modes." The choice is deliberate (non-developer ergonomics) and not changing, but it is now named at the decision site so future maintainers see the reasoning.
- `references/skill-conformance.md` "Coach-mode source staging" expands to describe the bridge-probe classification, the bindfs operational quirks, and the user-native-path discipline.
- New SKILL.md `## Talking To The User` section codifies a communication style for the agent. Default audience is non-developer; the section names three rules — don't narrate investigations (reframe as honest context with phrases like "thanks for bearing with me — your environment is slightly different than I was expecting"), end every turn with a clear user-facing next step (structured-choice tool when available; otherwise a visible command, a short option list, or a direct question), and don't bury the load-bearing element of a message in prose. Includes a length-discipline rubric (setup work / troubleshooting / education / reporting-back) and a concrete before/after example from a real Cowork session that narrated four pivots to the user when one summary line would have served better.
- RC5 final polish updates README positioning with the pipeline-script / local-dashboard / agent-skill framing and a pipeline UI capture, corrects SKILL.md's stop-server expectation to reflect that `run.py` detaches the server and returns to the prompt, and adds backlog entries for optional agent-assisted `.env` setup and `run.py --stop` / `--status`.

### Added

- `docs/install.md` keeps the release-artifact install paths (Claude Desktop / Claude Code / direct Python) unchanged; the post-invocation language is aligned with the post-install skill model.

### Resolved From Backlog

- None in this release.

### Notes

- This is a coordinated release: the skill-side changes above ship alongside README/bootstrap positioning work owned by the project lead. The release-artifact install path is the README's responsibility; SKILL.md starts after the user has invoked the installed skill.
- No GitHub Release has been published for `1.1.0`; the current downloadable release remains [`v1.0.0`](https://github.com/bretthowell/miro-to-lucid/releases/tag/v1.0.0).

## [1.0.0] - 2026-05-20

### Published Release

- Published source repository: <https://github.com/bretthowell/miro-to-lucid>
- Published GitHub Release: <https://github.com/bretthowell/miro-to-lucid/releases/tag/v1.0.0>
- Published tag: `v1.0.0`
- Tagged commit: `e71ec5ecb1d876bd2179658511ff774a546a5b7f`
- Published distribution version: `1.0.0-2026-05-20T20-55-00Z`
- Published assets:
  - `miro-to-lucid-1.0.0-2026-05-20T20-55-00Z.zip`
  - `miro-to-lucid-1.0.0-2026-05-20T20-55-00Z.skill`
  - `miro-to-lucid-1.0.0-2026-05-20T20-55-00Z.SHA256SUMS`
  - `miro-to-lucid-1.0.0-2026-05-20T20-55-00Z.SHA256SUMS.sig`
  - `signing-public.pem`
- Release-signing public key fingerprint: `8d0046f1d1caa34c5d61a24ae3b8959ef098b8f4bc668b22a0d67a62ef95ac1c`
- Release verification before upload:
  - `.zip` and `.skill` were byte-identical.
  - `shasum -a 256 -c` verified both archives against `SHA256SUMS`.
  - `openssl dgst -sha256 -verify` verified the detached signature over `SHA256SUMS`.

### Added

- Local Miro-to-Lucid migration CLI with OAuth, extraction, translation, Lucid packaging, and optional upload.
- Localhost-only web console with DAG workflow, setup guidance, OAuth helpers, run history, replay, generation, upload, verification, and report access.
- Persistent local run archives for replay and fidelity iteration.
- Local-first TDD harness with mocked provider behavior.
- Claude Skill distribution under `skills/miro-to-lucid`.
- MIT license, provider/use notices, and security disposition.
- Timestamped skill zip packaging via `make package-skill`, now producing both a canonical `.zip` and a byte-identical `.skill` alias so Claude Desktop / Claude Code installers can consume the artifact directly without renaming.
- `SHA256SUMS` release manifest generation and optional detached maintainer signatures for release integrity verification.
- GitHub contribution templates, issue templates, CI workflow, and release workflow.
- README Quick Start section, `docs/install.md` walkthrough for Claude Desktop / Claude Code / direct Python paths, and an agent-operated opt-in update-check protocol documented in `SKILL.md` and `docs/install.md`.
- `skills/miro-to-lucid/references/skill-conformance.md` and `skills/miro-to-lucid/references/security-invariants.md` recording the load-bearing skill-shape and security-posture choices in the source so future maintainers do not rewind them without re-review.

### Security

- Added localhost bind/Host checks, write-token protection for mutating web API routes, OAuth state validation, masked credential state, and gitignore rules for local secrets and generated artifacts.

### Resolved From Backlog

- None in this release.

### Notes

- Release artifacts are generated, not committed. Use GitHub Releases for downloadable zips.
