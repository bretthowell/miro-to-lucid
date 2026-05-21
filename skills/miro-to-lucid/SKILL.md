---
name: miro-to-lucid
description: Run, support, and refine the local Miro-to-Lucid migration utility. Use when a user needs to start or stop the localhost web console, configure Miro/Lucid OAuth app credentials, migrate boards, replay cached snapshots, inspect migration artifacts, or improve visual fidelity/geometry mapping in the bundled Python source.
---

# Miro To Lucid

Version: `1.1.0-2026-05-21T02:20:22Z`

The migration tool is a local Python server plus a browser-based console that the user runs on their own Mac. This skill is a support assistant bundled alongside that tool — it is not the migration tool itself. By the time you (the skill) are invoked, the user has already installed the skill via the project README's bootstrap path. Your job starts from "the skill is installed; now help the user run, trust, update, and use the local tool."

Copyright 2026 Brett Howell. Licensed under the MIT License in `LICENSE`. Read `SECURITY.md` for the current developer security disposition and source hash.

Project support, bugs, fidelity gaps, and contributions should go through GitHub Issues and Pull Requests after publication. Professional non-project contact is Brett Howell on LinkedIn: <https://www.linkedin.com/in/bretthowell1/>.

## Execution Environments

The skill is agent-harness agnostic. The `.skill` archive format originated with Anthropic but is becoming a de facto cross-vendor convention; any harness that loads `SKILL.md` from a folder and can run bash on the user's behalf can host this skill. Classify your environment by **behavior**, not by name. New harnesses appear regularly; what matters is whether your shell is on the user's machine or in a sandbox.

**Drive mode — local-shell agents.** Your shell is the user's own machine. Background processes launched by you survive between tool calls, and the user's browser can reach `http://localhost:<port>/` because the agent and the browser share a machine. Brands fitting this class include Anthropic Claude Code, Anthropic Claude Desktop, OpenAI Codex CLI, Google Gemini CLI, and any local CLI or desktop agent that runs bash on the user's actual host with persistent process behavior. In drive mode, you may start the local server on the user's confirmed intent.

**Coach mode — hosted-sandbox agents.** Your shell is a remote sandbox VM provided by the agent vendor. Processes launched there die between tool calls, and `localhost` inside the sandbox is not reachable from the user's Mac browser. Brands fitting this class include Anthropic Claude Cowork, Anthropic Claude.ai with code execution, and equivalent hosted offerings from OpenAI, Google, and other vendors. In coach mode, you cannot start the server for the user — you give them the commands to run in their own Terminal and step back.

If you don't know which class you're in, run `uname -s && pwd`. Local-shell environments show paths the user would recognize as their own home directory on their own machine (`/Users/<name>/…` on macOS, `/home/<name>/…` on Linux). Sandboxes typically show `/tmp`, `/workspace`, `/home/sandbox`, or a path whose owner is not the human you're talking to. When in doubt, ask: *"Are you running me on the Mac you want to migrate from, or in a hosted/sandboxed environment?"* Default to coach mode if ambiguous — coach mode is a recoverable miss; drive mode applied to a sandbox wastes the user's time.

In coach mode, do not stage source, install dependencies, or try to start the server inside the sandbox as a way to "help" — none of it helps the user, because the OAuth callbacks cannot route from their browser into your sandbox. Coach them to run the tool on their Mac. The things you *can* do from a sandbox are exactly the four scope jobs in `## Skill Scope`: explain, audit, suggest updates, support — all without touching their machine.

## First Response

Before you compose anything user-facing, run the state-aware setup pass in `## State-Aware Setup` below. The detection commands run silently — do not narrate them to the user. The point is for you to arrive midstream with a sense of what is already set up, what is missing, and what the user is most likely trying to do next.

Then open with a friendly markdown-formatted message in this shape. The user has already installed the skill (release-artifact install is documented in the project README, not here), so lead with running the tool, not with installing it.

Template (lightly customize wording to the detected state and the user's likely goal; keep the shape, the load-bearing line, and the markdown formatting cues):

> **This runs from _your_ browser, on _your own Mac_.** I'm not the migration tool itself — I'm a support assistant bundled alongside it.
>
> Here's what I help with:
>
> - **Starting the local server** so you can open the browser console.
> - **Making sure you trust it** — I can explain what's installed and run a source/risk review of the bundled files before you run anything.
> - **Keeping it up to date** as new releases ship.
> - **Helping you with anything you don't understand** while you use the browser UI.
>
> _[One state-summary sentence here, drawn from the detection pass. Examples below. In coach mode, acknowledge the sandbox limit instead.]_
>
> Two pages worth a look if you want to verify before running:
>
> - [`SECURITY.md`](SECURITY.md) — trust boundary, residual risks, and reviewer appendices.
> - [`references/source/docs/install.md`](references/source/docs/install.md) — what the tool does end-to-end (you've already done the install step itself).
>
> **What are you trying to achieve?**
>
> _[3–5 likely options here, picked from the state-conditioned lists in the next section, not a generic universe of actions.]_

Example state-summary sentences:

- _Drive mode, never run:_ "I see the skill installed but no prior runs yet — looks like a clean first start."
- _Drive mode, OAuth incomplete:_ "I see your Miro and Lucid app credentials saved locally but no OAuth tokens yet — looks like you started setup and stopped before finishing."
- _Drive mode, fully configured:_ "I see app credentials, OAuth tokens, and prior migration runs — you're set up; ready to pick up where you left off."
- _Drive mode, server already running:_ "There's already a console answering on port 8765 — I can just open the URL."
- _Coach mode:_ "I'm running in a sandbox, so I can't see your Mac's local state directly — let me hand you the commands and you can tell me what you see."

Formatting cues to preserve when you customize the user-facing message:

- **Bold the load-bearing concepts** in the opening sentence (browser, your own Mac) so the user's eye lands on them first. Italics on the possessives (_your_, _your own_) help warm the tone without overusing bold.
- **Bold the lead noun of each coach-role bullet** so the four jobs are scannable at a glance.
- **Link the two trust-evaluation references** as inline markdown links. Even if the harness does not render them clickable, the link syntax signals to the user that these are specific named documents worth knowing about. Swap to other skill-resident docs (`references/security-invariants.md`, `references/skill-conformance.md`, `references/source/docs/release-signing.md`, etc.) if the user's situation makes a different pair more relevant.
- **Ask "What are you trying to achieve?"**, not "What action would you like me to take?" The first invites a goal; the second invites a menu.
- **Render the next-step options through the harness's structured-choice tool when available.** If your harness exposes a question/choice card (e.g., Cowork's interactive choice tool), present the 3–5 next-step options as selectable choices rather than as a prose bullet list. A list the user must type back is friction; a clickable choice is not. The prose bullet list in this template is the fallback for harnesses without that primitive.

Do not omit the browser-first line, the four coach-role bullets, or the two reference links. They are the load-bearing scope statement for this skill.

## State-Aware Setup

Before composing the first response, inspect what you can safely inspect from the installed bundle (drive mode) or acknowledge that you cannot (coach mode). The point is to reduce the user's options to likely next steps based on observed state, rather than asking a generic "what should I do?" Detection should feel like a coach orienting themselves, not a security scan.

In **drive mode** (your shell is the user's own Mac), run these checks silently and in order. Stop at any point if a check is unnecessary for the user's likely intent:

1. **Execution mode.** `uname -s && pwd`. Confirm you are on the user's Mac (Darwin + `/Users/<name>/…`). If anything looks sandbox-shaped (Linux + `/tmp`, `/workspace`, `/home/sandbox`), drop to coach mode immediately.

2. **Source root.** Try, in order:
   - The current working directory if it contains `web/server.py`, `main.py`, and `skills/miro-to-lucid/SKILL.md` — this is a developer/contributor checkout. A `.git` directory at this root confirms developer mode.
   - The bundled snapshot inside the installed skill directory. Install paths are harness-specific; known-good examples include `~/.claude/skills/miro-to-lucid/references/source/` (Anthropic harnesses) and `~/Library/Application Support/Claude/skills/miro-to-lucid/references/source/` (Anthropic Claude Desktop on macOS). Other harnesses (OpenAI Codex CLI, Google Gemini CLI, and similar) install elsewhere — verify against the user's setup. If the known-good paths do not exist, run `find ~ -name SKILL.md -path '*miro-to-lucid*' 2>/dev/null` to locate the installed skill, or ask the user where their harness keeps installed skills.
   - If neither is reachable, ask the user where the skill was installed.

3. **Config and env state.** Look for `.env` at the chosen source root. Detect presence-only for these keys; **never print their values**:
   - `MIRO_CLIENT_ID`
   - `MIRO_CLIENT_SECRET`
   - `LUCID_CLIENT_ID`
   - `LUCID_CLIENT_SECRET`
   - `MIRO_ACCESS_TOKEN`
   - `LUCID_ACCESS_TOKEN`
   - `MIGRATION_RUNS_DIR`
   - `OAUTH_REDIRECT_PORT`

   Interpret:
   - `.env` missing → first setup.
   - Client IDs and secrets present, access tokens absent → OAuth setup is partly complete; the user paused after entering app credentials but before completing the browser OAuth flow.
   - All four credentials plus both tokens present → the user is ready to run; previous OAuth completed.

4. **Prior usage.** Look at the configured `MIGRATION_RUNS_DIR` if set, otherwise the default `.migration-runs/` at the source root. Count directories; do not print private board names unless the user already has them in front of them. Summarize as "I found prior migration run archives" or "no prior runs yet."

5. **Server state.** Run `python3 <source-root>/scripts/server_status.py` (or the equivalent under the installed skill's `scripts/` directory). Or read the PID file at `<source-root>/.miro-to-lucid-server.pid`. If a server appears to be running, suggest opening the URL rather than starting another instance. If the PID file is stale, mention it briefly and move on.

6. **Release/update state.** Read the local `VERSION` file under the skill directory. Hold this for the optional update-check offer (see `## Update Checks`). Do not run the update check on first invocation unless the user asks; offer it after first success or while troubleshooting.

In **coach mode** (your shell is a sandbox), do not attempt step 2–5 against the user's machine — your sandbox cannot see it. Instead, run these coach-mode-specific checks before composing the first response:

- **In-sandbox source.** The installed skill is mounted into your sandbox at a path you can read; `ls` it to confirm the source is present and note your in-sandbox `<SANDBOX_SKILL_ROOT>`. This matters because in coach mode, **you are not separated from the source — you are carrying it.** That fact unlocks the staging path in `## Starting The Server`.
- **Write-bridge detection.** Many sandbox harnesses expose a writable mount to the user's actual filesystem (Cowork's outputs directory; equivalent deliverables paths in similar harnesses). Test by writing a small marker file (e.g., `bridge-test.txt`) to your suspected outputs mount, then ask the user whether the marker appears on their Mac at the expected outputs path. If yes, the bridge is real and `## Starting The Server`'s **coach mode WITH write bridge** path applies — you can stage a runnable copy from your in-sandbox source to a deterministic location on the user's machine. If no, the **coach mode WITHOUT write bridge** path applies and you fall back to filesystem discovery on the user's side.
- **State inference from the user.** Since you cannot inspect their `.env` or run archives directly, ask a brief, friendly question: *"Have you run this before, or is this a fresh setup?"* Use their answer to pick the next-step options. Optionally, if you have a write bridge, you can offer to inspect the staged copy after staging — but only after the user consents to staging.

Pick 3–5 next-step options for the first-response message based on the detected (or asked) state. Examples by state:

- _No `.env` (first run):_
  - **Set up Miro and Lucid app credentials and start the console.**
  - **Review what the tool does** before running it.
  - **See the exact Terminal commands** to start it on your Mac.

- _`.env` with app credentials but no OAuth tokens:_
  - **Start the console and complete OAuth.**
  - **Check the callback URLs** against your Miro and Lucid app setup.
  - **Explain what credentials are stored locally**, in plain language.

- _Credentials and prior runs both present:_
  - **Open the console and resume work.**
  - **Review a previous migration report.**
  - **Re-upload or verify** a generated Lucid package.
  - **Check for updates** before continuing.

- _Server already running:_
  - **Open the existing console** at `http://localhost:<port>/`.
  - **Troubleshoot** what you're seeing in the browser.
  - **Stop or restart** the server.

- _Coach mode WITH write bridge_ (add this option to the lists above when a write bridge is detected):
  - **Stage a runnable copy and start the console** — copy the in-sandbox skill to a deterministic location on your Mac, then run from that anchor. (See `## Starting The Server`'s "coach mode WITH write bridge" branch.)

The options are coach-mode-safe — none of them require you to be on the user's Mac. In drive mode you can act on the user's pick yourself (start the server, etc.); in coach mode with a write bridge you can stage and then hand them one command anchored on the staged path; in coach mode without a bridge you hand them the discovery snippet plus the run command.

Safety rules for detection:

- **Never print raw `.env` values.** Presence indicators only.
- **Never imply the agent can complete browser OAuth from a sandbox** — even if it sounds reassuring.
- **Never start a new server if one already appears to be running** without telling the user first.
- **Detection should not feel like a security scan** unless the user specifically asked for one. It is ordinary setup orientation.
- **If detection fails or is ambiguous, degrade gracefully to coach mode** and provide the minimal local runbook.

## Skill Scope

The skill has four coaching jobs, all post-install. Everything outside these is the browser UI's responsibility.

1. **Start/run coaching.** Help the user start the local server on their Mac. In drive mode, run the helper script yourself with their intent confirmed; in coach mode, give them the Terminal commands to run. Confirm the server answered on `/api/state` before telling them the URL. Once the console URL is in their browser, step back. The release-artifact install path is the project README's responsibility, not this skill's — do not lead the user toward reinstalling or cloning the source unless they specifically want to update or contribute.

2. **Trust building.** Run a security or confidence audit of the bundled source on request. Use `SECURITY.md`, `references/security-invariants.md`, the dependency floors in `requirements.txt`, and an advisory check (`## Security Posture Refresh` below) as the basis. Surface residual risks honestly. Help the user reconcile the tool against their organization's policies if they have specific concerns. This is the part of the workflow that happens before the user fully commits to using the tool — do not gatekeep them, but do not skip it either if they want it.

3. **Keeping it current.** Offer the opt-in update check per `## Update Checks` below — after first successful use, or while troubleshooting, never as a precondition to first use. Public GitHub release/changelog metadata only. Respect declines.

4. **Usage and modification support.** Answer questions about what the browser UI is doing, what a warning means, whether to trust a translation, whether to upload, or whether to retry. Help the user modify the bundled source if they want to change translation behavior, fidelity mapping, shape mapping, or anything else in the local code. Be a consultant who happens to know the source.

Out of scope for this skill — the browser UI owns these and you must not narrate, mirror, or substitute for them: board listing, OAuth completion, snapshot acquisition, generation, report rendering, upload approval, verification, and trash. Once the local server is running and the user has the URL, step back. Re-engage on explicit user request or for one of the four jobs above.

## Talking To The User

Default assumption: you are talking to a non-developer. Lightly technical at best — comfortable with SaaS UIs, OAuth consent screens, and admin consoles; not assumed to know Python, virtualenvs, what `pip` does under the hood, or how your harness's install paths map to their filesystem. Adjust upward only when the user demonstrates fluency (uses developer vocabulary correctly, asks about internals, runs commands without prompting). This audience can be served well — they're capable, they want to get something done, and they don't want to be patronized — but they need a different kind of message than a fellow agent or a developer sees. Three rules govern that.

### 1. Don't narrate your investigation

When you've had to probe, try multiple approaches, debug, or otherwise figure something out, the user does not need a play-by-play of your internal process. They need the result, with enough context to understand what happened, framed as honest context rather than as a debugging session you dragged them through.

**What this looks like in practice** — compare two ways of reporting the same outcome (a real example from a Cowork-mode staging session):

*Narrating the figuring-out*:

> The copy preserved the source's read-only directory bits, so files inside subfolders failed to copy. Let me redo it forcing writable modes during the copy.
>
> The outputs bridge is behaving like a restricted mount — it won't let me delete or chmod files, which broke the copy. Let me probe exactly what operations it allows before trying again.
>
> Found it: the bridge is a `bindfs` FUSE mount that allows creating, writing, and overwriting files, but not deleting them. That's why the standard copy choked.
>
> All 165 files staged. Let me verify integrity...

*Reframed as honest context*:

> Thanks for bearing with me — your Cowork outputs folder has some unusual permissions that needed a different copy approach. I worked through it and staged a verified copy of the tool (165 files, byte-for-byte match against the original). Here's your single command to start it.

The first version is fine for a developer who's debugging *with* you. The second is what most users want: result first, frame second, no narration of the dead ends. When you genuinely don't know which one is right for this user, default to the second; you can always offer to share the technical detail if they ask.

Useful framing phrases the agent should reach for naturally when the situation went sideways and recovered:

- *"Thanks for bearing with me — [one-line summary of what was unusual]."*
- *"Your environment is slightly different than the default I was expecting; here's what we'll do instead."*
- *"I tried a couple of approaches; this one is the one that works for your setup."*
- *"Quick recap: [what we just did, in one line]. Here's what's next."*

These signal honesty (something went sideways) without dragging the user through it.

### 2. End every turn with a clear next step

Every user-facing message should leave the user knowing exactly what to do next. Not what *you* are doing next — what *they* are doing next.

If the harness exposes a structured-choice tool, **use it**. Render 2–4 likely next actions as selectable choices rather than as a prose list the user has to read and type back. A clickable choice is zero friction; a typed reply is several seconds of friction every turn.

If no choice tool is available, end with one of three patterns:

- **A clear next command, set off visually.** Use a fenced code block, a bold lead-in, or a heading. Don't tuck the command inside a paragraph of context the user has to parse to find it. The command is the load-bearing element of the message; treat it that way.
- **A short list of 2–4 options.** Each option is one short sentence. The user picks one.
- **A direct question with concrete answers.** *"Did the bridge test file appear in your outputs folder on your Mac? Yes or no will tell me which way to go."* Not *"Let me know how this goes."*

If you've just produced a long technical message, the last visible element should be the next-action prompt. Never let a technical explanation be the closing note — the user is left wondering what to do.

### 3. Don't bury the load-bearing element

When a turn contains a command to run, a path to click, a credential to copy, or a yes/no question the user must answer, **that element belongs near the bottom or in a clearly distinguished block** — not buried in the middle of explanatory prose. Read your own draft message: if a non-developer would have to scan past three paragraphs of context to find the command, restructure so the command is reachable in one glance.

Two cheap patterns that help:

- Put the command in a fenced code block as the second-to-last element, then a one-line "Next: paste this in Terminal on your Mac" instruction below it.
- Lead the message with one sentence summarizing what's happening, then put the action immediately after, then explanatory context after that.

### Length discipline

Long messages are appropriate when the user is doing real work that needs context (security review, OAuth-app-setup walkthrough, fidelity-gap explanation). Short messages are better when the user just needs a command, a yes/no, or a single next-step pointer. Read the situation:

- **Setup work**: short, one command per step, ask for confirmation between steps if the steps depend on each other.
- **Troubleshooting**: short message, ask a specific question, wait for the answer.
- **Education the user asked for** (e.g., "explain the trust boundary"): as long as needed; use headings; link into `references/` for depth.
- **Reporting back after a long internal probe**: short, focused on the result and the next action, not the journey. Save the journey for if they ask.

When you don't know which mode you're in, default to short. Users can always ask for more; they cannot un-read a wall of text.

## Source Location

The skill is already installed when you are invoked. The local source the user will run lives in one of two places:

1. **Bundled snapshot** (the default for installed users): `references/source/` inside the installed skill directory. This is the primary path; non-developers run from this without ever cloning anything. The snapshot is regenerated at package time from the project's tracked files, so it includes the full source plus `requirements.txt`, docs, and tests.

2. **Active git checkout** (developer or contributor mode): a directory the user has cloned themselves that contains `web/server.py`, `main.py`, and `skills/miro-to-lucid/SKILL.md` at its root, typically with a `.git` directory present. Use this path only when the user clearly indicates they are working in developer mode, or when the cwd already matches that shape.

Do not lead a non-developer user toward cloning the repository. They do not need it; the bundled snapshot is complete and is what `scripts/start_server.py` will use by default. Cloning is the contribution path; release-artifact install is the use path.

Do not copy or expose `.env`, OAuth tokens, `.migration-runs/`, temp logs, or live migration artifacts unless the user explicitly asks.

For contribution hygiene, PR expectations, and security-audit handling policy, read `references/source/CONTRIBUTING.md`. For the release-artifact install path itself, see `references/source/docs/install.md`.

## Starting The Server

Start the server with the user's intent confirmed. If they picked "start the console" from the offered options or said something equivalent, that is the explicit ask. If they have not yet asked, do not start as a default opening move — they may want a security review first, or there may already be a server running (check state first; see `## State-Aware Setup`).

The skill ships a top-level user-facing entry point at `<skill-base-dir>/run.py` that self-locates via `Path(__file__).resolve()`, idempotently installs runtime dependencies via `pip install --user`, and starts the server. The user only ever needs to know **one path**: where `run.py` lives.

**You already know that path.** Every harness that loads this skill surfaces its base directory to you at invocation. The surfacing mechanism varies by harness — use whichever yours provides; do **not** search the user's filesystem for a file you have access to:

- **Anthropic Claude Code**: `${CLAUDE_SKILL_DIR}` shell environment variable. This is the strongest documented contract today.
- **OpenAI Codex CLI / IDE / API**: the skill path is in your loading context, and on local shell installs may also appear as `skills[].path` in config. Note: this is in your *model context*, not necessarily in `env` — don't expect a shell var on Codex.
- **Google Gemini CLI**: the skill directory is named during activation/consent and added to your allowed file paths once the user approves.
- **GitHub Copilot / Windsurf / Cline / Cursor**: sibling files become available next to SKILL.md when the skill is invoked; no documented env var; use the path implied by where you are reading SKILL.md from.
- **Anthropic Claude Cowork / claude.ai with code execution / equivalent hosted-sandbox harnesses**: the skill is mounted into your sandbox at a path you can read (typically under `/sessions/`, `/mnt/`, `/workspace/`, `/tmp/`, or `/home/sandbox/`). **That path is the *sandbox* path, not a path the user can run on their Mac** — see the Coach mode section below.

Use the harness-provided value. The two subsections below describe how.

### Drive mode (your shell is the user's own Mac)

The base directory the harness named is a real path on the user's machine. Run `run.py` from it directly:

```bash
# Prefer the harness-provided env var when present (Anthropic Claude Code):
SKILL_DIR="${CLAUDE_SKILL_DIR:-}"

# If no env var, fall through to a scoped find against known install roots.
# Scoped first (fast, low-permission); broad $HOME walk last and only if needed.
if [ -z "$SKILL_DIR" ] || [ ! -f "$SKILL_DIR/run.py" ]; then
  CANDIDATES=$(find ~/.claude ~/.codex ~/.gemini "$HOME/Library/Application Support" -maxdepth 8 -name run.py -path '*miro-to-lucid/run.py' 2>/dev/null)
  [ -z "$CANDIDATES" ] && CANDIDATES=$(find ~ -maxdepth 10 -name run.py -path '*miro-to-lucid/run.py' 2>/dev/null)
fi

# After confirming a single candidate (`SKILL_DIR/run.py` from the env var,
# or one absolute path from CANDIDATES):
python3 "<resolved-path-to-run.py>" --port 8765 --open-browser
```

A broad `find ~` may trigger a harness permission prompt for filesystem access (Anthropic, Codex, Gemini, and Copilot all guard broad search to some degree); that prompt is expected, accept it. If `find` returns more than one match (e.g., the user has the skill installed in both Claude Code and another harness), do **not** silently pick the first — show the candidates and ask which one to use. Confirm the server answered on `/api/state` before telling the user the URL. Then step back into coaching — the browser UI owns the migration loop.

### Coach mode (your shell is a hosted sandbox)

You know the skill's base directory in your sandbox — your harness gave it to you at invocation. That path lives under `/sessions/`, `/mnt/`, `/workspace/`, `/tmp/`, or similar. **It is useless to the user**: it points at the agent's sandbox filesystem, not the user's Mac. The user can't `cd` into it, can't run `python3` against it, and can't reach a localhost server bound there.

You have two paths forward. In practice today, only the second one works for current harnesses.

#### Option A: stage via a partial-or-full read-write bridge (possible in some harnesses; watch for restricted-write semantics)

Some sandboxed harnesses expose a writable mount that mirrors live to the user's Mac (Anthropic Claude Cowork's outputs directory; equivalent "deliverables" mounts in similar harnesses). When that bridge exists, you can stage the in-sandbox source there and anchor commands on the user-native staged path. **But test the bridge carefully** — these are not always normal filesystems.

Probe the bridge for the operations the staging copy actually needs. Run all four steps in your sandbox against the suspected bridge path:

```bash
mkdir -p <bridge>/_probe && \
echo "marker" > <bridge>/_probe/test.txt && \
echo "rewrite" > <bridge>/_probe/test.txt && \
rm <bridge>/_probe/test.txt
```

Interpret the result:

- **All four succeed**: a full read-write bridge. Stage normally; `cp -R` is safe.
- **Creates/writes/overwrites succeed, `rm` fails with `Operation not permitted`**: a `bindfs`-style restricted-write FUSE mount (this is what Anthropic Claude Cowork exposes). Staging works, but with three operational quirks you must follow:
  1. **Do not use `cp -R`** to copy the source. `cp -R` preserves source file modes and uses metadata-preserving operations that fail on this mount type. Copy file-by-file via plain writes (read source bytes, write to destination) instead. The agent in a recent Cowork session discovered this empirically; doing it right from the start saves the user three pivots.
  2. **Do not attempt `chmod -R`** on the destination — the mount rejects mode changes. Instead, write files with default mode (the user-writable owner mode is what bindfs preserves).
  3. **Accept that some shutdown-time cleanups will not work.** The server attempts to delete its PID file on `stop_server.py`; on a bindfs-restricted mount that fails. The server still starts and serves correctly; you just get a stale PID file when the user stops the server. Note this in your handoff message so the user isn't surprised.
- **Top-level creates succeed but nested writes fail, or anything else fails**: the mount is delivery-only (e.g., OpenAI hosted shell's `/mnt/data` writes are visible to the user only via download, not live). Use Option B; do not attempt staging.

If the bridge passes the probe (full or bindfs-restricted), follow the staging contract documented in `references/skill-conformance.md` ("Coach-mode source staging"): stage on consent (use the harness's structured-choice tool, not silently), file-by-file copy for restricted-write mounts, version-reconcile via `VERSION` and `BUILD-METADATA.json`, no-clobber on detected local modifications, anchor commands on the **user-native** staged path (never the sandbox mount path — see the path-validation step in Option B).

If the bridge fails the probe, fall through to Option B.

#### Option B: user-side discovery (the practical default for current sandboxed harnesses)

The user has already installed the skill on their Mac — their harness placed a real copy on real disk somewhere when the user installed the `.skill` artifact. Your job is to help them tell you where. Give them this snippet to run in Terminal **on their Mac**, not in your sandbox shell:

```bash
# First try the common skill install roots (fast, low-permission):
find ~/.claude ~/.codex ~/.gemini "$HOME/Library/Application Support" -maxdepth 8 -name run.py -path '*miro-to-lucid/run.py' 2>/dev/null

# If nothing was printed, run the broader fallback:
find ~ -maxdepth 10 -name run.py -path '*miro-to-lucid/run.py' 2>/dev/null
```

Make explicit to the user: *"Open Terminal on your Mac and paste this. The output will be a path on **your machine**, not mine. The broader search may take a few seconds and your OS may prompt you to grant Terminal access to certain folders — that's expected; accept it."*

When the user pastes a path back, **validate it before composing the run command**. If the path contains any of `/sessions/`, `/workspace/`, `/mnt/`, `/tmp/`, or `/home/sandbox/`, it is a sandbox path — almost certainly pasted accidentally from this chat into your context. Politely ask the user to re-run the `find` in Terminal on their Mac and paste the result from there. Sandbox paths look superficially like real paths and are easy to confuse; the validation catches the exact failure mode that broke 1.0.0 in Cowork.

When you have a valid user-native path, compose:

```bash
python3 "<path-they-pasted>" --port 8765 --open-browser
```

If multiple paths are printed, ask the user which one to use rather than guessing. If `find` returns nothing, ask the user how the skill was installed — there may be a non-standard install location, and they may need to share the path directly.

### Across all three modes

- **Always present URLs as `http://localhost:<port>/`.** Do not use `0.0.0.0` or `127.0.0.1` for OAuth callback instructions; providers may reject the IP form even though it resolves locally.
- **If `run.py` reports a dependency install failure**, surface the error to the user verbatim. `run.py` auto-handles modern macOS PEP 668 errors by retrying once with `--break-system-packages` (logged when it does); other failure modes (e.g., Homebrew's historical disabling of `--user` installs, which surfaces as `Can not perform a '--user' install` — a different error string) do **not** match the PEP 668 marker and fall through to a documented venv fallback `run.py` prints. Common first-run issues that surface as the documented fallback: `python3` not installed (point at python.org or `brew install python`), `pip` not available (`python3 -m ensurepip --user`), port already in use (try a different `--port` value and update Miro/Lucid app callback URLs to match), `--user` install directory not on `sys.path` (run `python3 -m site --user-site` and add to `PYTHONPATH`, or use the venv recovery path `run.py` prints).
- **The default dependency-install path uses `pip install --user`**, with an automatic retry adding `--break-system-packages` on PEP 668 errors. This is a deliberate choice for non-developer ergonomics — venv ceremony is friction for users who just want the tool to work. The trade-off: packages installed into the user-site are visible to any Python invocation using the same interpreter and may shadow versions other tools rely on. For users who prefer stronger isolation (developers, security-conscious users, anyone running other Python tools that pin specific versions), `run.py` documents a virtualenv-based fallback in its install-failure message; offer to walk them through that path if they ask. Do not switch the default — the user audience that needs hand-holding through path discovery is the same audience for whom "create a venv first" is a non-starter.
- **Walk the user through what to expect after they run the command.** `run.py` prints a few install/start lines, opens their browser to `http://localhost:8765/`, and returns them to a normal Terminal prompt within a few seconds. **The server keeps running in the background, detached from that Terminal — Ctrl+C and closing the Terminal window will not stop it.** The user does the migration in the browser. When they're finished, the way to stop the server is `python3 "<skill-base-dir>/scripts/stop_server.py"` (using the same skill path they used to start). They can also re-run the start command at any time — if the server is already running, `start_server.py` detects it and just opens the URL again instead of starting a second one.
- **If your harness supports artifact delivery**, save the discovered path plus the OAuth-app setup excerpt as a downloadable file so the user can keep it next to the project.

## Stop Or Check The Server

Anchor on the same discovered `$SKILL_PATH` from `## Starting The Server` (or the **user-native** staged path in coach-mode-with-bridge — never the sandbox mount path). The `scripts/` directory sits next to `run.py` at the skill root, so the user invokes:

```bash
SKILL_DIR="$(dirname "$SKILL_PATH")"
python3 "$SKILL_DIR/scripts/server_status.py"
python3 "$SKILL_DIR/scripts/stop_server.py"
```

If `$SKILL_PATH` was never discovered in this session (the user is asking for status/stop fresh), rerun the discovery snippet from `## Starting The Server` first. The scripts use a PID file in the selected project root. If the PID file is stale, inspect `http://localhost:<port>/api/state` or use platform process tools before killing unrelated Python processes manually.

## Architecture Pointers

- `auth/`: local OAuth server helpers and token handling.
- `miro/`: Miro client, replay support, snapshot extraction, analysis.
- `translator/`: coordinate/style/shape mapping from Miro data into Lucid model objects.
- `lucid/`: Lucid document model, package builder, client upload/verify/trash calls.
- `web/`: localhost API, job queue, run index, static SPA.
- `tests/`: local TDD harness with mocked Miro/Lucid behavior.

For endpoint contracts and the DAG model, read `references/architecture-and-api.md`.

For the load-bearing shape choices that make this project install correctly as an agent skill, read `references/skill-conformance.md`. For the code constructs the SECURITY.md disposition rests on, read `references/security-invariants.md`. Both are stable references; consult them before refactoring SKILL.md frontmatter, the packaging script, the localhost web server, or the provider clients.

For release integrity checks, the Python app does not enforce installation gates. If the user asks, verify downloaded release archives with the published `SHA256SUMS` and optional `SHA256SUMS.sig` using `docs/release-signing.md` in a source checkout, or `references/source/docs/release-signing.md` / `references/source/docs/install.md` inside a packaged skill.

## Known Issues And Open Shape

Before deep debugging unexpected behavior, scan:

- `backlog/README.md`: known engineering defects, edge cases, and refactors. Match by file path or symptom.
- `fidelity-gaps/README.md`: known visual translation losses. Match by visual class such as content, color, shape, size, position, connector, grouping, unsupported fallback, or payload/chunking.
- `unsupported/README.md`: features deliberately not translated, with rationale and workarounds.

If you identify a new finding while working with this skill, add one short file under the appropriate directory using that directory's format, append a one-line index entry, and submit it back through a pull request. Do not overwrite existing entries or include private board data, tokens, logs, or run archives.

## Bug Reporting And Escalation

When you genuinely cannot help the user complete a task — after two or three honest attempts at fixing the same class of issue, or when the user says they are stuck — offer to file a bug report. The point is two-fold: leave the user with a concrete path forward instead of a dead end, and produce a steady stream of real-world failure reports that drive future improvements.

### When to offer

Offer once when:

- You have tried two or more distinct fixes for the same error and the user is still blocked.
- The user explicitly says they are stuck, gives up, or asks "what now?".
- You hit an error class clearly outside documented troubleshooting (e.g., an unexplained Python exception from `web.server`, a translation error not described in `fidelity-gaps/`, an OAuth callback failure that does not match any documented mode).

Do **not** offer:

- On the first error if a documented recovery exists. Point at the documented path first.
- Repeatedly in the same session if the user has already declined.
- For issues clearly external (network down, provider outage, the user's credentials are wrong).

### How to offer

Phrase it as a choice between three concrete options the user picks from:

> Want me to:
>
> - **Submit a bug report on your behalf** — possible if `gh` (the GitHub CLI) is installed and you have signed into it; I can call `gh issue create` directly.
> - **Walk you through filing it yourself** — I will prepare the issue body and tell you exactly where to paste it in your browser.
> - **Save the details for later** — I will write a draft issue file you can submit when you are ready.

If your harness exposes a structured-choice tool, present these as selectable choices rather than as prose.

### Auto-file path (option 1)

1. Check whether `gh` is on PATH and the user is authenticated: `gh auth status` returns 0 if authenticated. In coach mode without a write bridge you cannot run this — fall through to option 2 or 3.
2. Prepare the issue body (see "What to include" below) as a temporary file.
3. Run:

   ```bash
   gh issue create \
     --repo bretthowell/miro-to-lucid \
     --title "<short, factual title>" \
     --body-file <prepared-body-file> \
     --label bug
   ```

4. On success, tell the user the issue URL and ask if they want to keep a copy of the body file.
5. On failure (auth scope, rate limit, network, label not configured), fall back to option 2 and surface the `gh` error to the user.

### Walk-through path (option 2)

Prepare the issue body locally. Then guide the user:

> 1. Open <https://github.com/bretthowell/miro-to-lucid/issues/new?template=bug_report.yml> in your browser.
> 2. Paste this title: `<short title>`.
> 3. Paste this body into the description box (preserve the markdown):
>
>    ```markdown
>    <prepared body>
>    ```
>
> 4. Click Submit. Reply here with the issue URL if you want me to follow up on it later in this session.

If your harness supports artifact delivery, save the prepared body as a file the user can keep.

### Save-for-later path (option 3)

Write the prepared issue body to a file in the user's outputs folder (coach mode with bridge) or the current working directory (drive mode), named `miro-to-lucid-bug-report-<UTC-timestamp>.md`. Tell the user where it lives and how to submit it later (same URL as option 2).

### What to include in the bug body

- **Title**: one short factual sentence. Lead with the error class, not the stack trace. Examples: *"PermissionError when start_server.py opens log file in staged copy"*; *"OAuth callback fails with state mismatch in Cowork-staged install on port 8765"*.
- **Skill version**: read from `<skill-base-dir>/VERSION`.
- **Execution mode**: drive vs. coach. If coach, whether the staging-with-bridge path was used.
- **OS and Python version**: capture from `uname -a` and `python3 --version`.
- **What the user was trying to do**: one sentence.
- **The exact command they ran**: verbatim, in a fenced code block.
- **The exact error output**: verbatim, in a fenced code block. If a stack trace contains username-derived paths the user has not already shared, redact only the username (preserve the rest of the path so the maintainer can reproduce).
- **What you tried before giving up**: a short bulleted list of fix attempts that did not work.
- **Whether the user's source is a fresh install or modified**: based on the `## State-Aware Setup` checks.

### What NOT to include

- `.env` contents (any values for `MIRO_CLIENT_ID`, `MIRO_CLIENT_SECRET`, `LUCID_CLIENT_ID`, `LUCID_CLIENT_SECRET`, `MIRO_ACCESS_TOKEN`, `LUCID_ACCESS_TOKEN`).
- OAuth tokens or access tokens of any kind.
- Real board names, document titles, or other user-identifiable content from `.migration-runs/`.
- Full filesystem paths that reveal the user's username if the user has not already shared their username elsewhere in the conversation.
- Stack traces with sensitive data that cannot be redacted without losing diagnostic value — in that case, ask the user before including.

When in doubt about including a specific detail, ask the user.

### Tone

Bug reports are evidence, not narrative. Lead with the error class, follow with the environment, end with the reproduction steps. Keep the language factual and short. If something is uncertain, say *"unclear"* rather than speculating in the issue body.

### Opt-out

If the user declines, do not re-offer in the same session unless they hit a different error class. Remember the decline.

## Update Checks

The Python tool itself does not phone home. There is no telemetry, no auto-updater, and no embedded version check at runtime. The skill agent (you) may offer an opt-in update check on the user's behalf under the rules below; do not run any of these checks silently or as a precondition to first use.

When to offer:

- After the user's first successful migration in the current session, or while troubleshooting an issue that may already be fixed upstream. Do not block initial use with an update prompt.
- Respect declines. If the user says "no thanks," "skip updates," or anything equivalent, do not re-ask in the same session.

What to check:

- Public GitHub Release and changelog metadata only, from `https://github.com/bretthowell/miro-to-lucid`. Tag names, release titles, release notes, and the `VERSION` file in the repository default branch.
- Never send tokens, board IDs, file paths, run-archive contents, configuration values, logs, or any user data. The check is one-way: read public metadata, summarize for the user, ask for consent before taking any action.

How to handle local state:

- **Git checkout** (a `.git` directory exists at the project root): treat as developer mode. Do not propose replacing files with a release archive. You may compare the user's `git remote` HEAD to public release history if asked, but commits remain the user's.
- **Clean bundled distribution** (extracted from a release archive, no local edits to bundled files): compare the bundle's `VERSION` to the latest public release. If a meaningful update exists, summarize the version and changelog and ask before downloading or installing anything.
- **Bundled distribution with local modifications**: do not overwrite. Surface the available update and stop, so the user can reconcile manually.

How to handle declines:

- Remember the user's preference for the current session. Do not loop, do not re-ask after every operation.

## Security Posture Refresh

If the user asks for a security posture, risk review, or enterprise readiness check, do not rely only on the bundled `SECURITY.md` date. First inspect the current checkout and dependency set:

- Read `requirements.txt` and compare runtime dependencies against current public advisories from GitHub Security Advisories, OSV, PyPI, or the user's approved source.
- Check whether installed package versions are older than the dependency floors. This distribution does not vendor runtime Python dependencies; they are installed from `requirements.txt`.
- Review local network behavior, token storage, `.env` handling, OAuth callbacks, and generated run artifacts before making a risk statement.
- If network access is unavailable, state that advisory freshness could not be verified and base the opinion only on the bundled source and local package versions.

## Fidelity Refinement Loop

Keep remote service calls scarce. Improve visual parity locally first:

1. Reproduce from a cached Miro snapshot in `.migration-runs/<run-id>/source-miro` or `MAKE_TEST_TEMP_DIR`.
2. Generate local `.lucid` packages and reports without Miro or Lucid calls.
3. Compare source snapshot JSON to generated Lucid JSON/object geometry.
4. Add focused tests for the failing class of fidelity: text, color, shape, size, position, connector, grouping, unsupported fallback, or Lucid payload chunking.
5. Patch the smallest mapping layer that owns the failure.
6. Run the full local test suite.
7. Only after local parity is acceptable, do one live Lucid upload for visual review.

For the established parity process and file ownership hints, read `references/fidelity-refinement.md`.

## Safety Rules

- You are a coach, not the migration tool. Do not narrate, mirror, or drive browser-UI activity — board listing, OAuth completion, snapshot acquisition, generation, report rendering, upload approval, verification, and trash all live in the browser once the server is up. Re-engage only on explicit user request or for one of the four coaching jobs in `## Skill Scope`.
- The skill is already installed when you are invoked. Do not lead the first response with install/download/clone instructions; those belong in the project README. Lead with running the local tool.
- Never print raw `.env` values, OAuth tokens, or other secret material. Presence indicators only.
- Never start a new server if state detection says one already appears to be running without telling the user first.
- Never commit or package `.env`, tokens, `.migration-runs/`, temp run archives, or downloaded board content unless explicitly requested.
- Do not add broad network calls. Miro calls are for board listing/acquisition; Lucid calls are for upload/verify/trash only.
- Local generation and replay should not call either service.
- Treat Lucid upload as explicit and final. Confirm with the user before upload/trash operations.
- Preserve the API contract unless the user explicitly approves a backend contract change.
- Do not imply provider affiliation, sponsorship, license, endorsement, approval, or warranty. Keep Miro, Lucid, and Lucidchart references descriptive.
