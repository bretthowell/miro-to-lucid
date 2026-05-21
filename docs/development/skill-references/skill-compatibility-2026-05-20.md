Status: current as of May 20, 2026. The hypothesis is mostly right: the idiomatic pattern is “use the skill root the harness already exposed; never discover it with filesystem search.” The refinement is that there is no universal cross-vendor runtime variable. Claude Code has the cleanest documented self-location contract; OpenAI/Codex exposes the skill path in model context/local shell configuration; Gemini exposes the skill directory during activation/consent and adds it to allowed paths; GitHub Copilot/Windsurf/Cline make skill files available but document less about runtime self-location.

Bottom line

A portable SKILL.md should treat self-location as a harness-provided root, not as a filesystem discovery problem.

In drive mode, invoke bundled files from that root, then let the entry script self-locate relative to its own file. In coach/hosted-sandbox mode, treat every visible path as internal unless the harness explicitly documents a host bridge. Do not tell the user to cd into a sandbox path. Stage a zip/project/output through the official artifact, branch, PR, download, or user-selected host path.

There is now an emerging de facto standard around Agent Skills: a directory with SKILL.md, YAML frontmatter, progressive disclosure, sibling scripts/resources, and relative paths from the skill root. Anthropic, OpenAI, Google Gemini CLI, GitHub Copilot, Windsurf, Cline, and Cursor have all moved toward that pattern, but the self-location API is not standardized.  ￼

⸻

Capability matrix, part 1 — Q1–Q4

Harness	Q1. Self-location	Q2. Execution topology	Q3. Path translation	Q4. Writable bridge
Claude Code CLI / local Desktop Code	Documented contract: use ${CLAUDE_SKILL_DIR}, defined as the directory containing the skill’s SKILL.md; official examples run scripts through that variable.  ￼	Drive mode. Local Claude Code runs on the user’s machine with access to project files, terminal, and git state; Desktop Code can run locally against files directly.  ￼	Native path equals shell path for local execution. No translation needed.	Native filesystem is the bridge. Outputs should be written into the project or another explicitly granted directory.
Claude Code web / Desktop remote Code	Project/repo skills are available in the cloud VM, but the self-location contract is still the skill root visible to Claude Code; use ${CLAUDE_SKILL_DIR} when present.  ￼	Coach/cloud mode. Runs in Anthropic-managed VMs; web sessions persist if browser closes.  ￼	Repo path in VM is not a user-native path. Public docs do not expose a deterministic VM→host path mapping.	Official bridge is repo-oriented: commit/branch/PR or session outputs, not a native host path. No documented “host path of this sandbox file” API found.
Claude Cowork	No skill-specific self-location variable found in Cowork docs. Cowork is a desktop hosted/local-hybrid agent; use granted project/folder paths rather than searching. Undocumented for skills.	Runs “directly on your computer” but shell/code run inside an isolated VM on the computer; can perform long-running/scheduled tasks while app is open/awake.  ￼	Path model is local isolated VM plus selected folders. Docs do not publish a general VM-path→native-path mapping API.	Cowork says it can deliver outputs to the filesystem, but the exact programmatic native-path bridge is not documented in retrieved docs.  ￼
Claude.ai with Skills / analysis tool	Claude.ai supports uploaded/custom skills, but public docs do not document a self-location env var equivalent to ${CLAUDE_SKILL_DIR} for the hosted analysis tool. Undocumented.  ￼	Hosted sandbox / coach mode. Claude analysis executes in an isolated cloud environment.  ￼	Sandbox paths are not user-native paths; no deterministic mapping found.	User-visible downloadable artifacts are the bridge; no documented native-host path.
OpenAI Codex CLI / IDE local	Documented context path: Codex starts with each skill’s name, description, and file path; OpenAI local shell skills pass skills[].path.  ￼	Drive mode when local shell/CLI. Codex CLI uses OS sandboxing around the local workspace; approvals/config control read/write/network.  ￼	Local path is the user’s native path when running in local shell/CLI.	Native filesystem/project workspace. Additional dirs require explicit configuration such as --add-dir.  ￼
OpenAI Codex app / OpenAI API hosted shell	Hosted skills are mounted into the hosted shell; OpenAI docs say skills can run in hosted shell and are attached/mounted, but no cross-host native path exists.  ￼	Hosted sandbox / coach mode. Shell runs in hosted containers; reusable while active; filesystem is temporary.  ￼	Container path is not host path. No documented user-native mapping.	/mnt/data is explicitly documented as the path for user-downloadable artifacts in the hosted runtime.  ￼
ChatGPT agent / ChatGPT Skills	ChatGPT supports skills as reusable workflow bundles, but public docs do not expose a local filesystem self-location contract for skills. Undocumented.  ￼	ChatGPT agent uses its own virtual computer with tools including browser, terminal, APIs, and connectors; this is not documented as drive-mode access to the user’s native filesystem.  ￼	No documented sandbox→native path mapping.	Downloaded/uploaded files and ChatGPT artifacts are the bridge; no documented native host path.
Gemini CLI	During skill activation, Gemini shows the skill name, purpose, and directory path it will access; after approval it injects the SKILL.md body and folder structure and adds the skill directory to allowed file paths.  ￼	Usually drive mode, but sandboxing is configurable. Gemini CLI supports background shell behavior and optional sandboxing.  ￼	Local mode: no translation. Sandboxed mode: docs describe allowed paths/sandboxing, but not a general host path mapping.  ￼	Local filesystem in drive mode. In sandbox mode, only configured allowed paths are reliable; no documented native bridge API found.
Gemini desktop / hosted agentic surface	No official, separate desktop skill self-location contract found beyond Gemini CLI. Undocumented.	Google’s public skill docs found here are Gemini CLI-oriented. Cloud Shell examples use cloud-specific workarounds such as --no-localhost, which is evidence of coach-mode topology in that environment, not a general desktop contract.  ￼	Undocumented.	Undocumented.
GitHub Copilot VS Code / Copilot CLI local	Skills are folders under documented locations; when invoked, Copilot discovers all files in the skill directory and makes them available. Official instructions tell scripts to run “from this skill’s base directory,” but no env var like ${CLAUDE_SKILL_DIR} is documented.  ￼	Drive mode for local VS Code/CLI sessions; Copilot CLI sessions run in the background on the local machine and can continue independently.  ￼	Local path is native.	Native workspace/filesystem.
GitHub Copilot cloud agent	Skills/custom instructions can be used, but no documented skill self-location variable found. Undocumented.	Cloud/coach mode. Copilot cloud agent works autonomously in a GitHub Actions-powered environment.  ￼	Runner path is not necessarily user-native; no user-host path mapping.	Git branch/commit/PR is the sanctioned bridge, not a native filesystem path.
Cursor	Cursor docs/search results identify Agent Skills as an open-standard mechanism, but retrievable official docs did not expose a self-location env/API. Undocumented. Community convention uses skill folders under .cursor/skills, .claude/skills, .codex/skills, and global equivalents.  ￼	Local editor agent by default; cloud behavior/path bridge not verified from official docs retrieved.	Undocumented.	Undocumented; assume workspace/local filesystem only unless Cursor Cloud docs specify otherwise.
Windsurf / Cascade Skills	Skills live under .windsurf/skills/<skill-name>/ or global ~/.codeium/windsurf/skills/<skill-name>/; supporting files next to SKILL.md become available when invoked. No self-location env/API documented.  ￼	Primarily drive-mode editor agent in documented flow.	No sandbox path translation contract found.	Local workspace/global skill folders. No hosted bridge contract found in retrieved docs.
Cline	Skills are enabled experimentally; metadata is loaded at startup, full SKILL.md via use_skill; resources are accessed via read_file and scripts can be executed. No self-location env/API documented.  ￼	Local VS Code extension/agent workflow in retrieved docs.	No hosted path translation contract found.	Local workspace/global skill folders.
Aider	Does not document SKILL.md support in retrieved docs. Nearest equivalent is convention files such as CONVENTIONS.md loaded via /read, --read, or config.  ￼	Local CLI drive mode.	Not applicable.	Native filesystem.
Continue	Does not document Agent Skills support in retrieved docs. Nearest equivalents are MCP tools, rules, slash commands, and context providers.  ￼	Local IDE agent workflows plus configured tools/MCP.	Not applicable unless an MCP/tool provides its own path model.	Native workspace or MCP-specific bridge.

⸻

Capability matrix, part 2 — Q5–Q8

Harness	Q5. Permissions	Q6. Entry point + Python deps	Q7. Staging executable code to host	Q8. Standardization status
Claude Code CLI / local Desktop Code	Default Claude Code asks before file edits/shell commands; skill allowed-tools can pre-grant listed tools while the skill is active, after trust rules.  ￼	Official idiom: call bundled scripts via ${CLAUDE_SKILL_DIR}/scripts/...; cloud docs include Python, pip, poetry, uv, pytest, ruff.  ￼	Accepted when the user trusts the skill/project; review project skills before trusting because skills can include executable instructions/scripts.  ￼	Claude Code follows Agent Skills open standard and extends it with command/frontmatter features.  ￼
Claude Code web / remote	Cloud sessions have network controls and setup scripts; actions run in isolated VM.  ￼	Use setup scripts / dependency installation in the cloud session; setup-installed packages can persist via cached environment, while mid-session installs do not carry over.  ￼	Stage through repo changes/PRs, not by copying to a host-native path.	Same Claude Code skill standard.
Claude Cowork	Only selected folders are accessible; user is warned Claude can read/write/delete connected files.  ￼	Undocumented for skills. For local VM tasks, prefer project-local venv or toolchain setup.	Outputs to filesystem are part of product claim, but executable-code staging security details are not documented in retrieved docs.  ￼	No skill contract verified for Cowork specifically.
Claude.ai Skills / analysis	Hosted execution is isolated; custom skills are uploaded by the user. Skill-side permission details not equivalent to Claude Code docs.  ￼	Prefer no implicit host install. Use sandbox-local deps or staged instructions.	Stage downloadable artifacts only; do not claim host installation.	Anthropic skills are the source convention, but hosted self-location remains undocumented.
OpenAI Codex CLI / IDE local	CLI has sandbox modes and approval policies; default network is off, workspace-write/on-request asks before outside edits/network.  ￼	Skill path is in context; run scripts from that path. For Python, use venv/uv/pipx rather than global/user installs under PEP 668.  ￼	Accepted only within the user-approved workspace/sandbox policy; high-impact actions should be gated behind explicit approval.  ￼	OpenAI says skills are compatible with the Agent Skills standard and supported in Codex CLI, IDE extension, app, and API.  ￼
OpenAI hosted shell / Codex app / API	Hosted container; no sudo; filesystem temporary; user-download path is /mnt/data.  ￼	Install only inside ephemeral container or package artifacts; OpenAI docs support hosted/local shell, but local host installs require local execution mode.  ￼	Yes as a downloadable artifact, but executable staging should be explicit and user-reviewed; OpenAI warns to inspect skills and gate impactful actions.  ￼	OpenAI-compatible Agent Skills.
ChatGPT agent / Skills	ChatGPT agent asks for confirmation before consequential actions and warns about prompt injection risks.  ￼	No documented host dependency install path. Treat as hosted unless OpenAI exposes local shell.	Download/review artifact pattern only.	ChatGPT skills use portable SKILL.md bundles.  ￼
Gemini CLI	On activation, user consents to the skill directory; skill directory is added to allowed file paths. Gemini also supports tool allowlists and approval modes.  ￼	Use relative/bundled scripts from the approved skill directory. If Python deps are needed, prefer project/skill venv; Gemini sandboxing/allowed paths affect where deps can be written.  ￼	Drive mode: acceptable inside approved paths. Sandboxed mode: stage into allowed paths only.	Gemini CLI states Agent Skills are based on the open standard and supports .agents/skills aliases.  ￼
GitHub Copilot local	allowed-tools can preapprove tools; otherwise Copilot prompts. GitHub warns that skills can include arbitrary shell commands and should be inspected before use.  ￼	Official examples put scripts/resources next to SKILL.md; docs instruct running from the skill base directory.  ￼	Accepted with user trust; gh skill includes provenance/version pinning and warns skills are not verified.  ￼	GitHub says Agent Skills are an open standard supported in VS Code, Copilot CLI, and cloud agent.  ￼
GitHub Copilot cloud	GitHub Actions runner permissions and org policy govern execution; self-hosted runners have additional security guidance.  ￼	Use repo setup conventions, not host-native installs.	Stage as branch/commit/PR.	Same Copilot skill standard, but cloud path mapping is not documented as host-native.
Cursor	Officially retrievable permission details for skills were not found. Undocumented.	Undocumented. Use bundled scripts/relative paths by convention.	Undocumented.	Supports Agent Skills per official search result; exact implementation details not fully retrievable here.  ￼
Windsurf	Supporting files become available when skill invoked; detailed permission prompt semantics not found.  ￼	Use sibling scripts/resources in the skill folder; no dep bootstrap standard documented.	Undocumented.	Supports Cascade Skills and cross-agent-compatible .agents/skills / .claude/skills locations.  ￼
Cline	Resources accessed through Cline tools such as read_file; scripts may be executed. Permission prompt details are not fully specified in the retrieved skill docs.  ￼	Use scripts under the skill folder, but no self-location env/dependency bootstrap contract found.	Undocumented.	Cline skills follow the folder/SKILL.md progressive-loading pattern.  ￼
Aider	Not skill-based. Local CLI permissions are whatever the user grants to the process/repo.	Use project docs/config, not skills.	Native filesystem only.	No SKILL.md support verified; nearest is read-only convention files.  ￼
Continue	Not skill-based in retrieved docs. Tool permissions are via IDE/tool/MCP configuration.	MCP servers/custom tools/rules, not skills.	MCP/tool-specific.	No Agent Skills support verified; nearest equivalents are MCP, context providers, rules, and commands.  ￼

⸻

Recommended idiomatic pattern

1. Skill root resolution: never search the filesystem

The skill should say, in effect:

Use the skill base directory provided by the harness. Do not locate this skill with find, mdfind, recursive $HOME scans, or hardcoded install-path enumeration.

Resolution order:

1. Claude Code: use ${CLAUDE_SKILL_DIR}. This is the strongest documented contract.  ￼
2. OpenAI Codex / OpenAI local shell: use the skill path included in context or configured in skills[].path.  ￼
3. Gemini CLI: use the activated skill directory shown during consent and added to allowed file paths.  ￼
4. GitHub Copilot: use the skill’s base directory / sibling files made available when the skill is invoked; do not assume an env var.  ￼
5. Windsurf/Cline/Cursor: use sibling files from the invoked skill directory by convention; mark self-location as harness-specific/undocumented unless the harness later documents an env var.

For a bundled run.py, the portable pattern is: the agent invokes the script from the known skill root; the script self-locates relative to __file__ after launch. That avoids both $HOME search and hardcoded install-path tables.

2. Drive-mode branch

Use this branch when the shell is the user’s machine: Claude Code local, Codex CLI local, Gemini CLI unsandboxed/local, GitHub Copilot local, Windsurf/Cline/Cursor local editor agents.

Recommended behavior:

* Launch from the harness-provided skill root.
* Write outputs only into the workspace or a user-approved directory.
* Start localhost services only in drive mode, where the user’s browser can reach them.
* For long-running processes, rely only on the harnesses that document background/session behavior; for example, Claude Code local and Copilot CLI local document local terminal/session behavior, while Gemini CLI documents background shell handling settings.  ￼
* Use a local virtual environment for Python dependencies.

For Python dependencies, the safest modern rule is:

Do not run pip install --user or global pip install from a skill. Create a project/skill-local venv, or use uv/pipx where appropriate. Avoid --break-system-packages except in an explicitly ephemeral sandbox or after the user consents.

That is because PEP 668 tells Python package managers not to install into externally managed global environments by default, and Homebrew-style environments can block even --user installs because user-site packages still affect interpreter import paths.  ￼

3. Coach-mode / hosted-sandbox branch

Use this branch when execution is in a hosted VM/container: OpenAI hosted shell, ChatGPT agent, Claude Code web/remote, GitHub Copilot cloud, Claude.ai analysis, or any cloud runner.

Recommended behavior:

* Treat the skill path as sandbox-internal.
* Do not tell the user to cd into sandbox paths such as /mnt/data, cloud repo paths, or VM mount paths unless the command is meant to be run inside that same sandbox.
* Do not claim localhost is user-browser reachable unless the harness documents a tunnel/preview.
* If the user needs a local runnable tool, stage a zip/folder/script through the official bridge:
    * OpenAI hosted shell: /mnt/data is documented for user-downloadable artifacts.  ￼
    * GitHub Copilot cloud / Claude Code web: use repo branch/commit/PR workflow rather than a native path.
    * ChatGPT/Claude.ai: use downloadable artifacts or attached files.
    * Cowork-like local isolated VM surfaces: only use documented selected-folder/output mechanisms; otherwise ask the user to choose a native destination.
* If code is staged to host, include a version marker, manifest, and clear instruction that the user is about to run code copied from a sandbox.

4. Fallback for harnesses without skill-root disclosure

For Aider, Continue, or any skill-like harness that does not expose a skill root:

* Prefer a user-supplied path: “Run this from the folder containing SKILL.md.”
* Or use the harness’s native equivalent:
    * Aider: convention files / repo docs.  ￼
    * Continue: MCP server, rules, slash command, context provider.  ￼
* Only as a last resort, ask the user where the skill was installed. Do not recursively search the user’s home directory.

⸻

What changed recently since early 2025

The biggest change is that Agent Skills became a visible cross-vendor convention, not just an Anthropic/Claude pattern. Anthropic’s Agent Skills spec defines the core SKILL.md folder format and progressive disclosure model; OpenAI now documents Agent Skills across Codex, API, and ChatGPT; Gemini CLI added Agent Skills with .agents/skills compatibility and explicit activation consent; GitHub Copilot documents Agent Skills across VS Code, CLI, and cloud agent; Windsurf and Cline now expose similar folder-based skill systems.  ￼

The second important change is that Claude Code now has the clearest self-location solution: ${CLAUDE_SKILL_DIR}. That supersedes older brittle guidance like searching ~/.claude/skills or guessing install directories.  ￼

The third change is that hosted/local execution split is now explicit in several ecosystems. OpenAI distinguishes hosted shell from local shell; Claude Code distinguishes local, cloud, and remote-control modes; GitHub distinguishes local Copilot agent sessions from cloud agent execution; Gemini exposes configurable sandboxing.  ￼

The fourth practical change is dependency hygiene: modern macOS/Homebrew/Linux Python environments increasingly enforce PEP 668-style externally managed environments, making global or --user installs a bad default. Skill docs should assume venv/uv/pipx-style bootstrap, not global pip.  ￼

⸻

Open uncertainties and documentation gaps

1. No cross-vendor SKILL_ROOT variable exists. Claude has ${CLAUDE_SKILL_DIR}; OpenAI/Codex exposes a path in context/config; Gemini exposes and grants the directory at activation; others mostly rely on “files next to SKILL.md are available.”
2. Sandbox→host native path translation is generally undocumented. OpenAI documents /mnt/data as a downloadable artifact path, but not as a native host path. Claude/GitHub cloud workflows are repo/artifact-oriented. No major hosted harness documented a general “tell me the user-native path corresponding to this sandbox mount” API in the sources found.
3. Cursor’s official skill details were not fully retrievable. Search results confirm Agent Skills support, but I could not verify an official self-location variable, permission model, or cloud bridge contract from accessible docs.
4. Permission-prompt behavior for broad filesystem search is only partially documented. Claude, Codex, Gemini, and Copilot document approval/sandbox/allowed-path concepts. But exact “find ~ causes N prompts” behavior is harness/version-specific and not usually specified as a contract. The safer conclusion is still solid: broad search is outside the skill’s pre-granted path model and should not be used.
5. Dependency declarations are not standardized across Agent Skills. Some harnesses allow scripts/resources; some expose tool-dependency metadata; cloud environments preinstall different tools. There is no single portable requirements.txt bootstrap contract across all harnesses.
6. Localhost reachability is topology-dependent and rarely part of skill docs. In drive mode, localhost usually means the user’s machine. In hosted mode, localhost means the sandbox unless a preview/tunnel is documented. The skill should branch explicitly rather than infer.

⸻

Practical recommendation to embed in SKILL.md

Use language like this:

Use the harness-provided skill directory. In Claude Code, use ${CLAUDE_SKILL_DIR}. In Codex/OpenAI local shell, use the skill path provided in context/config. In Gemini CLI, use the activated skill directory that was granted access. In other skill-aware harnesses, use the directory containing this SKILL.md and its sibling files as provided by the harness. Do not search $HOME, Application Support, or global skill directories to find this skill. If running in a hosted sandbox, do not present sandbox paths to the user as local paths; stage files through the harness’s artifact/download/branch/PR mechanism or ask the user for a native destination path.

That pattern satisfies the definition of done: it avoids filesystem search in common cases, avoids unusable sandbox paths, preserves local drive-mode behavior, and degrades honestly where the harness does not document enough.