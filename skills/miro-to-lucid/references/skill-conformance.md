---
title: Skill Conformance Notes
maintained_in_skill: true
purpose: explain load-bearing shape choices so contributors and agents don't rewind them by accident
---

# Skill Conformance Notes

This document records the choices in this project that exist to satisfy current packaging and validation assumptions for the agent-skill format. The format originated with Anthropic (and the validator referenced below is Anthropic's `skill-creator` plugin) but is becoming a de facto cross-vendor convention; harnesses from OpenAI, Google, and other vendors are converging on the same `.skill` archive layout. The constraints below are described as the project currently understands them. These are not arbitrary stylistic decisions. Changing them can break installation, validation, or downstream agent discovery in ways that are hard to debug after the fact.

If any of these constraints stop matching what the surrounding ecosystem requires (skill validators, installers, harness loaders), update this document at the same time as the code so future readers see why the shape changed.

## SKILL.md frontmatter

The frontmatter is intentionally minimal. Project-validation assumptions (as of this writing) limit top-level keys to a small allowlist - `name`, `description`, `license`, `allowed-tools`, `metadata`, `compatibility`. This project uses only `name` and `description`. Do not add other top-level keys without first confirming the current validator's accepted set, because unknown keys cause validation to fail and the skill to be rejected at install time.

Additional shape rules the project assumes:

- `name` is `miro-to-lucid` - kebab-case, ASCII letters/digits/hyphens only, no leading/trailing hyphen, no consecutive hyphens, length under 64 characters.
- `description` is one or two sentences ending with a "Use when..." trigger phrase. It is the primary mechanism through which Claude decides whether to invoke this skill, so it should remain concrete and slightly biased toward including likely user vocabulary ("Miro migration", "board to Lucid", "Miro export", "Lucid import") so the skill triggers when users describe the task in their own words.
- The description is plain text. No angle brackets, no Markdown markup, no internal newlines.

## SKILL.md body size

The body is intentionally short. The current target is well under the project's soft cap (roughly 500 lines), with deeper material pushed into `references/`, `backlog/`, `fidelity-gaps/`, and `unsupported/`. Loading a small SKILL.md plus selective references is what makes the skill cheap to consult and easy for downstream agents to scan.

When adding to SKILL.md, prefer creating a new reference file and adding a one-line pointer to SKILL.md rather than expanding the body inline.

## Top-level user entry point: `run.py`

This skill ships a top-level `run.py` at the skill root (next to `SKILL.md`), not under `scripts/`. That placement is intentional and breaks with the skill-creator convention of putting executable code under `scripts/`. The reason: `run.py` is the **user's** entry point — the single command a non-developer pastes into Terminal — whereas the scripts under `scripts/` are the **agent's** entry points and operate one level lower (start/stop/status helpers consumed by `run.py` or by the agent directly).

The contract:

- `run.py` lives at the skill root and self-locates via `Path(__file__).resolve().parent`. Everything downstream — `requirements.txt`, the bundled server source at `references/source/`, the helper scripts under `scripts/` — is resolved relative to that self-location.
- The user invokes it as `python3 <path-to-run.py> [--port 8765] [--open-browser]`. The user only ever needs to know **one path**; every other path is derived inside the script.
- `run.py` performs an idempotent dependency check (try-import-then-install) and shells `scripts/start_server.py` with `--project-root` set to the resolved bundled source. It never uses `--upgrade` (avoids disturbing the user's wider Python environment) and never uses `sudo`. See SECURITY.md for the residual-risk language about the user's Python environment.
- If the placement is moved (e.g., `run.py` relocated under `scripts/`), the SKILL.md discovery snippet (`find ... -path '*miro-to-lucid/run.py'`) will not find it, and the user-facing flow breaks. Coordinate any move with the SKILL.md runbook and the test fixtures in `tests/test_run_entrypoint.py`.

skill-creator's documentation does not currently describe the "user runs a bundled script on their own machine while the agent is in a sandbox" pattern. This skill's `run.py` plus the SKILL.md discovery/staging runbook is the load-bearing pattern that fills that gap. Upstream feedback to skill-creator about this gap is tracked in `backlog/`.

## Coach-mode source staging

When the agent runs in a hosted sandbox (Cowork-style; see SKILL.md `## Execution Environments`) the skill source is mounted into the agent's sandbox at a harness-specific path the agent can read. Many such harnesses also expose a write bridge — a mount that surfaces on the user's actual filesystem (Cowork's outputs directory; equivalent deliverables paths). When that bridge is available, the agent stages a runnable copy of the in-sandbox source to a deterministic location on the user's Mac, on the user's explicit consent, and anchors every subsequent command on that staged path. Staging eliminates the discovery problem entirely.

The staging contract:

- **Consent first.** Staging writes executable Python to the user's machine. Offer it through the harness's structured-choice tool as one of the next-step options, not as a silent side effect. This matches the trust posture of the rest of the skill — auditing-before-running gates the same way installing-before-running does.
- **Probe the bridge before trusting it.** Test all four of mkdir + write + overwrite + delete on a nested probe path under the bridge mount. The result classifies the bridge:
  - **All four succeed** → full read-write bridge. Stage with `cp -R` or equivalent.
  - **Creates / writes / overwrites succeed; `rm` fails (`Operation not permitted`)** → `bindfs`-style restricted-write mount. This is what Anthropic Claude Cowork's outputs directory provides. Staging is still feasible but with operational quirks:
    1. **Do not use `cp -R`.** It preserves source modes via metadata operations that fail on this mount type. Copy file-by-file via plain writes (read source bytes, write to destination) instead.
    2. **Do not run `chmod -R`** on the destination — the mount rejects mode changes. Files written via plain writes get the user-writable owner mode that the mount preserves.
    3. **Accept that some shutdown-time cleanups will not work.** The server attempts to delete its PID file on shutdown; that fails. The server starts and runs correctly; the user just gets a stale PID file. Mention this in the user-facing message so they aren't surprised.
  - **Top-level creates only; nested writes fail, or any other operation set fails** → delivery-only mount (e.g., OpenAI hosted shell's `/mnt/data` writes are visible to the user only via download, not live). Do not stage; use the discovery fallback in SKILL.md's coach-mode Option B.
- **Reconcile every time, not trust by presence.** Before overwriting a staged copy at the target path, compare `VERSION` and `BUILD-METADATA.json` between the in-sandbox source and the staged copy. If they match and there are no detected local modifications, reuse. If `VERSION` mismatches, re-stage. **If the staged copy shows local modifications**, do not clobber — surface and stop. This matches the existing `## Update Checks` "bundled distribution with local modifications" rule.
- **Deterministic placement.** Place the staged copy under a known subfolder name (`miro-to-lucid-runtime/`) of a parent the user has either granted or that the harness exposes by default (Cowork's outputs mount). The path becomes a deterministic anchor; the user never has to `find` it.
- **Hand the user the user-native path.** The path the harness shows you in the sandbox is **not** the path the user sees in their Mac filesystem. Cowork's sandbox writes to `/sessions/.../mnt/outputs/...` while the same folder surfaces on the user's Mac as `~/Library/Application Support/Claude/.../outputs/...`. Give the user the path their Terminal can `cd` into.

When the bridge fails the probe or doesn't exist (coach mode without bridge), the agent falls back to filesystem discovery on the user's side via a scoped `find` snippet that the user runs in their own Terminal. Both staging and discovery converge on the same anchor: a single absolute path to `run.py`.

## Archive directory prefix

Every entry inside the distributable archive lives under a single top-level folder named `miro-to-lucid/`, matching the skill folder on disk. This is what compatible skill loaders (Anthropic Claude Desktop, Anthropic Claude Code, OpenAI Codex CLI, Google Gemini CLI, and similar) look for when locating `SKILL.md`. If the prefix is renamed - either by changing the skill folder name without updating `scripts/build_skill_zip.py`, or by changing the script without renaming the folder - installers will fail to find the entry point.

The on-disk skill folder name, the in-archive prefix, and the `name:` value in the frontmatter must remain identical.

## Distribution extension and format

The build script produces both:

- `miro-to-lucid-<version>.zip` - the canonical release artifact. This is what the GitHub Release workflow attaches as the primary download, and what existing scripted consumers expect.
- `miro-to-lucid-<version>.skill` - a byte-identical copy renamed to `.skill`. This is the extension Anthropic's `skill-creator` plugin produces and that compatible skill installers (Anthropic Claude Desktop, Anthropic Claude Code, and equivalent OpenAI / Google harnesses converging on the format) accept directly without a rename step.

Both files must be byte-identical (the CI workflow verifies this with `cmp`). A timestamped `SHA256SUMS` manifest is also written so users and agents can verify the archive bytes, and maintainers can optionally attach a detached signature for that manifest. The pointers `dist/latest-miro-to-lucid-zip.txt`, `dist/latest-miro-to-lucid-skill.txt`, and `dist/latest-miro-to-lucid-checksums.txt` are written on every build so release tooling and CI can locate them.

Do not change any filename pattern or pointer name without updating `.github/workflows/release.yml` and `.github/workflows/ci.yml` in the same change.

## Build-time exclusion lists

`scripts/build_skill_zip.py` defines three sets that keep the distributable clean:

- `EXCLUDED_DIR_NAMES` - run archives, caches, editor state, virtualenv directories. Removing entries from this set risks shipping local migration data or developer environment debris.
- `EXCLUDED_FILE_NAMES` - local secrets (`.env`), server-runtime state (`.miro-to-lucid-server.{log,pid}`), and `SECURITY.md`. `SECURITY.md` is listed here so it is excluded from the source-tree hash; it is re-included in the shipped archive when `exclude_security=False` so users can read the disposition from the bundle.
- `EXCLUDED_SUFFIXES` - generated archives, logs, PID files, bytecode. These are build outputs, never inputs.

If a new category of generated or sensitive file appears in the source tree, add it to the matching set in the same commit that introduces it.

## Source snapshot composition

The checked-in `references/source/` tree is not the release authority. At package time, `scripts/build_skill_zip.py` copies the skill into a temporary build tree, removes the stale `references/source/` copy from that temporary tree, and regenerates it from the current tracked project files.

The generated source snapshot excludes `skills/` so the skill does not contain a recursive copy of itself. Normal source files, docs, `.github/` metadata, and `SECURITY.md` are included when tracked and not excluded by the generated/state/secrets/cache filters.

Do not manually copy root files into `skills/miro-to-lucid/references/source/` as a release step. If the source snapshot is stale in a package, fix the package builder rather than the checked-in mirror.

## SECURITY.md hash semantics

`hash_tree()` calls `iter_files(root, exclude_security=True)` so `SECURITY.md` is not part of the documented `source_hash`. This is what allows new reviewers (Gemini, Claude, future audits) to append second/third opinion sections without invalidating the hash claim already written into the document.

Do not move the hash exclusion to cover the rest of the source tree, and do not stop excluding `SECURITY.md`. The body of source files *is* in the hash by design; that is the integrity claim. Only the disposition document is appendable in place.

## Knowledge-base file shape

The three knowledge-base directories - `backlog/`, `fidelity-gaps/`, `unsupported/` - each follow a strict convention:

- The directory's `README.md` is an index ("spine"), one line per entry. Index lines are not paragraphs. This keeps the directory scannable for both humans and downstream agents even when there are hundreds of entries.
- Each entry is its own short file (target near 80 lines), named `<PREFIX>-NNN-<short-slug>.md`, with YAML frontmatter and a small fixed body. The prefixes are `BACKLOG`, `FID`, and `MIRO`/`LUCID` respectively.
- Entries are append-only. Do not reflow, consolidate, or silently remove entries; archive them under `resolved/` at release boundaries and link the change in `CHANGELOG.md`.

These conventions are what allow agents using the skill to answer "is this a known problem?" without network access. Compacting entries back into one large document defeats that.

## Related documentation

- [`security-invariants.md`](security-invariants.md) records the code constructs the project-level security disposition rests on.
- [`source-origin.md`](source-origin.md) explains the bundled source snapshot and how to contribute upstream changes.
- The top-level `CONTRIBUTING.md` covers PR hygiene and the knowledge-base contribution flow.
