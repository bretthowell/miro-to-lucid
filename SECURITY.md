---
title: Security Review And Risk Disposition
version: 1.1.0-2026-05-21T00:11:16Z
reviewed_at_utc: 2026-05-21T00:11:16Z
review_type: developer_security_risk_disposition
review_posture: security-minded developer opinion, not certification
source_hash_algorithm: sha256-tree-v1
source_hash: a537db8b055dca474f1c78b1e43130d6085de18100a0d667bc27b7490ae93730
source_hash_file_count: 162
source_hash_scope: composed skill directory excluding generated/state/secrets/cache/archive files and SECURITY.md self-references; package-time source snapshot generated from tracked project files excluding skills/
---

# Security Review And Risk Disposition

This document is a developer security disposition for the Miro-to-Lucid local migration utility. It is an opinion based on source review and local tests, not a security certification, compliance attestation, warranty, or provider approval.

## Overall Opinion

In our opinion, this project is acceptable for controlled internal evaluation as a single-user, localhost-bound migration assistant when operated by a user who is permitted to access the relevant Miro and Lucid workspaces.

The residual risk is moderate. The main risks are local credential storage, retained migration artifacts on disk, and explicit remote actions performed under the authenticated user's authority.

## Trust Boundary

This is not a hosted multi-user service. The intended trust model is:

- one local Mac user;
- one local Python process bound to `localhost`;
- one browser session on the same machine;
- OAuth credentials created by the user or organization;
- provider access authorized by the user; and
- local run archives controlled by the user's filesystem and endpoint policies.

## Principles Used For This Conclusion

- Keep network exposure local wherever practical.
- Separate remote reads, uploads, verification, and trash actions from local generation.
- Prefer local replay and report-based review before any live upload.
- Avoid returning raw credentials or tokens through status APIs.
- Preserve full source availability so a trusted agent or reviewer can inspect, test, and modify the tool before use.
- Treat provider terms, app credentials, account authorization, and workspace access rights as the user's and organization's responsibility.

## Areas Considered

The review considered the OAuth helpers, configuration handling, CLI orchestration, Miro extraction, Lucid upload/verify/trash client, local web server, web security helpers, status model, job runner, run index, static UI, Makefile, tests, skill wrapper, user-facing `run.py` entry point, helper scripts, documentation, license, and bundled source snapshot.

## Findings

The web server is designed for localhost use. Bind-host and Host-header checks materially limit exposure to the local machine instead of the network.

Mutating web API routes require a per-process write token returned by local state and sent by the SPA in a custom header. This is an appropriate local CSRF mitigation for a single-user loopback tool. OAuth browser callbacks remain an expected exception because providers redirect the browser to the callback endpoint.

OAuth state validation is present. The UI and state APIs report credential/token presence through masked indicators rather than raw secret values.

Network calls are limited to provider OAuth/token exchange, Miro board/list/item/image acquisition, Lucid import upload, optional Lucid metadata/content verification, and optional Lucid trash operations. Replay, translation, package generation, and fidelity work can run without provider calls.

Lucid upload and trash are explicit remote-effect actions. Local generation does not silently upload. Trash operations act through the authenticated user's account and should be treated as deliberate administrative actions.

The distributable skill is intended to contain source, tests, documentation, and helper scripts, but not `.env`, OAuth tokens, run archives, generated `.lucid` packages, logs, PID files, caches, bytecode, or local migration artifacts.

The skill-root `run.py` helper starts the local console from the installed bundle and may install declared runtime dependencies with `pip install --user` if imports are missing. On PEP 668 `externally-managed-environment` failures, it retries once with `--break-system-packages` while still using `--user`; other install failures fall through to a virtualenv recovery path. It deliberately avoids `sudo` and `--upgrade`; dependency installation remains visible local execution under the user's account.

Coach-mode staging guidance instructs agents, after explicit user consent, to make only the staged `miro-to-lucid` runtime copy writable for the user with `chmod -R u+w`. This is intended to recover from read-only sandbox file modes so the local server can write `.env`, run archives, log files, and PID files. It should not be applied outside the selected staged destination.

The project states that it is independent of Miro, Lucid, and Lucidchart, does not imply provider affiliation or approval, and leaves provider terms and access-right responsibility with the user and their organization.

## Residual Risks

Anyone with local browser or process access while the server is running may be able to interact with the local console.

Credential and token material is stored in a local env file rather than an OS keychain. This is simple and inspectable, but it relies on filesystem permissions, endpoint controls, and user handling.

Run archives may contain sensitive board content, including text, structure, metadata, generated Lucid JSON, cached images, reports, upload metadata, and verification output. The archive design intentionally favors reproducibility and fidelity improvement over automatic minimization.

Configurable provider endpoints are useful for testing, but a modified config can direct requests away from expected providers.

External Python packages, including any packages installed into the user's Python environment by `run.py`, remain part of the runtime trust base. User-site packages can be visible to every Python invocation using the same interpreter and may shadow versions other tools rely on; users seeking stronger isolation can run `run.py` against a dedicated virtualenv via `--python` and `--skip-install`.

Recursive permission repair during coach-mode staging relies on the agent selecting the correct staged destination path. The risk is bounded when the command is applied only to the user-approved staged copy, but it is still a local filesystem operation and should be treated with ordinary care.

Generated Lucid output may differ from the source board. This is primarily a fidelity risk, but it can become an operational data risk if users rely on incomplete or approximated migrations without review.

## Practical Mitigations

Operate the tool only on trusted endpoints. Protect the local env file and run archive directory. Authorize only accounts and workspaces the user is permitted to access. Run local generation and review the report before upload. Treat upload/trash actions as explicit remote operations. Use the bundled source and tests for agent-assisted review when the user or organization wants additional assurance.

## Source And Contribution Path

The skill includes source for review and offline operation. After `https://github.com/bretthowell/miro-to-lucid` is published, contribution work should use a shallow clone:

```bash
git clone --depth 1 https://github.com/bretthowell/miro-to-lucid.git
```

A shallow clone is sufficient to create branches and submit pull requests. Contributors can deepen history later if they need more context.

## Automated Security Review (Second Opinion)

**Reviewer:** Gemini 3.1 Pro
**Date:** May 20, 2026

An automated review by Gemini 3.1 Pro validates the developer security risk disposition statements above. The evaluation encompassed a read-only analysis of the repository's git history, `.gitignore` configurations, core API logic, local web server security implementations, and this `SECURITY.md` risk disposition.

**Key Findings:**
- **No Leaked Credentials:** A search of the git history for sensitive material (`MIRO_`, `LUCID_`, access tokens, API secrets) revealed no real credentials or PII. Only dummy/mock tokens used in test files were found.
- **Gitignore Hygiene:** The `.gitignore` is correctly configured to exclude sensitive files such as `.env`, `.migration-runs/`, and Python cache directories.
- **Zero Hardcoded Secrets:** A review of the core API clients (`lucid/client.py`, `miro/client.py`, `auth/*`) and static web assets showed no hardcoded provider keys, backdoors, or telemetry endpoints outside of the official Miro and Lucid domains.
- **Explicit Auth:** The application strictly relies on standard OAuth 2.0 authorization flows, persisting tokens safely out-of-band in the git-ignored local `.env` file as intended.
- **Local Web Server Security:**
  - **DNS Rebinding Protections:** The backend server explicitly checks `ALLOWED_HOSTS` and enforces a `localhost` interface binding. This materially limits exposure by preventing external network machines or cross-origin DNS rebinding attacks from reaching the backend process.
  - **CSRF Mitigations:** The web API effectively mitigates Cross-Site Request Forgery (CSRF) for its localhost loopback service by generating a unique, per-process `X-Miro-Lucid-Write-Token` on startup and requiring it as a custom header for all mutating endpoints.
- **Risk Disposition Alignment:** The tool's architecture correctly aligns with its stated threat model of a single-user local migration assistant. It appropriately acknowledges the residual risks inherent to filesystem-based secret storage (`.env`) and intentionally high-fidelity `.migration-runs` artifacts, accurately deferring the responsibility of endpoint security and data retention policies to the operating user.

**Conclusion:**
There are no obvious security bugs, unmitigated vulnerabilities, or credential leaks within the repository. The codebase implements solid, secure-by-default architectural decisions suitable for its scope as a local desktop ETL application and agent skill, carrying no obvious downstream risk or leakage, validating the statements in the primary disposition.

## Automated Security Review (Third Opinion)

**Reviewer:** Claude Opus 4.7 (1M context), Anthropic
**Reasoning configuration:** extra-high (`x-high`) thinking effort
**Date:** May 20, 2026

A read-only review by Claude Opus 4.7 (1M context), Anthropic's frontier reasoning model, was performed prior to public publication. The review used extended ("extra-high") deliberation and examined the complete repository — git history, ignore configuration, OAuth and configuration code, local web server and CSRF/host defenses, Miro and Lucid API clients, static UI, skill bundle and packaging script, Makefile, license, and documentation — independently of the Gemini review.

**Key Findings:**
- **Clean Git History:** The repository contains a single squash commit (`Release 1.0.0`). `.env` has never been tracked. A targeted scan for the exact local credential fragments present on the developer's machine returned zero matches anywhere in the tree. All `MIRO_*=` / `LUCID_*=` strings in tracked content are mock values inside the `tests/` fixtures.
- **Gitignore And Packaging Hygiene:** `.env`, `.migration-runs/`, `dist/`, `__pycache__/`, `.pytest_cache/`, generated `*.lucid` packages, PID files, and server logs are excluded from version control. The skill packaging script (`scripts/build_skill_zip.py`) independently excludes the same set of sensitive paths and computes a stable `sha256-tree-v1` source hash that intentionally omits `SECURITY.md` so that second-opinion sections can be appended without invalidating the disposition's integrity claim.
- **No Unsafe Primitives:** No use of `eval`, `exec`, `pickle`, `__import__`, `os.system`, `shell=True`, `yaml.load`, `compile`, or `marshal` anywhere in the Python source. The single `subprocess.Popen` call (server start helper) is invoked with an argument list — no shell interpretation. TLS verification is never disabled.
- **OAuth Implementation:** Standard authorization-code flow against the official Miro and Lucid endpoints over HTTPS. `state` is generated with `secrets.token_urlsafe(24)` and validated on every callback, including the manual paste-back path. Callback host is re-validated against `localhost`/`127.0.0.1`/`::1` before token exchange. Tokens are written only to the user-owned `.env` and are not returned through any status API.
- **Localhost Web Console:**
  - The bind host is hard-pinned to `localhost`; any other value raises before the socket is opened.
  - The HTTP `Host` header is validated on every request — read and write — defending against DNS rebinding from another origin in the same browser.
  - All mutating routes require an `X-Miro-Lucid-Write-Token` header carrying a per-process secret (`secrets.token_urlsafe(32)`) compared with `hmac.compare_digest`. This is an appropriate CSRF mitigation for a single-user loopback service.
  - Static file serving enforces a `Path.relative_to(STATIC_DIR)` containment check, and run-ID inputs reject path-traversal characters before they reach the filesystem.
  - The state API returns OAuth secrets only through masked indicators (`mask_value`), never as raw strings.
- **Static UI:** No third-party scripts, no CDN dependencies, no telemetry, analytics, or external network calls of any kind beyond user-clicked documentation links to `developers.miro.com` and `developer.lucid.co`. Every server-derived value interpolated into `innerHTML` is routed through `escapeHtml`. External doc links carry `rel="noreferrer"`.
- **Provider Trust Boundary:** Bearer tokens are scoped to the configured Miro and Lucid base URLs. Image asset URLs are fetched with the Miro token attached — bounded by trust in Miro's own API contract — which is a reasonable trade-off for board-image caching in a single-user local tool and is consistent with the document's "Configurable provider endpoints" residual-risk language.
- **Disposition Alignment:** The implementation accurately reflects the threat model described in this document. Network exposure is constrained to loopback; remote effects (Miro read, Lucid upload, Lucid trash) are explicit and separately confirmable; local generation and replay paths require no remote calls; and the skill bundle deliberately preserves full source so a trusted reviewer or agent can re-verify before use.

**Conclusion:**
This review finds no leaked credentials, no committed PII, no obvious security vulnerabilities, no telemetry or covert network paths, and no downstream risk beyond the residual risks already enumerated above. The code consistently chooses secure-by-default constructions appropriate to a single-user, localhost-bound migration utility and its bundled agent skill. The primary developer disposition, and the independent Gemini second opinion, are validated.

**Follow-up — 2026-05-20 (Claude Opus 4.7):** The 1.1.0 post-install reframe is primarily SKILL.md prose, harness-agnostic wording,
packaging-version constants, README, and CHANGELOG; no OAuth, web server, signing, or build-logic changes. The RC2 `run.py` entry point adds a local
wrapper for dependency checks and server startup; its `pip install --user` and PEP 668 `--break-system-packages` retry behavior, plus the RC4 staged-copy chmod guidance, are documented in this disposition's findings and residual risks.
The disposition above stands, and the documented `source_hash` has been recomputed in the frontmatter for the v1.1.0 release-prep source state.

## Automated Security Review (Fourth Opinion)

**Reviewer:** OpenAI Codex, GPT-5-class coding/reasoning agent
**Reasoning configuration:** extra-high (`x-high`) reasoning effort
**Date:** May 20, 2026
**Reviewed commit:** `4d8b05d Add optional release integrity signing`
**Reviewed source hash:** `sha256-tree-v1 e76d838d26a9661087faddde7ac09e02db2e6f6533101e05f1f6b681b61b0509`
**Reviewed source file count:** 150

A read-only publication-readiness review was performed across the reachable Git history, tracked source tree, bundled skill, composed source snapshot, packaging behavior, release-integrity scripts, OAuth helpers, local web console, provider clients, documentation, tests, dependency posture, and ignored-artifact boundaries. The Gemini and Anthropic Claude review appendices already present in this document were considered as written repository context only; this statement is an independent review, not a coordinated or jointly-authored conclusion.

**Review Scope:**
- The reviewed tree includes the dependency-floor and Miro bearer-token hardening, support/identity/funding metadata, skill knowledge-base entries, install/update guidance, skill-shape and security-invariant rationale, composed source snapshot generation, packaging safety tests, checksum manifest generation, and optional detached OpenSSL signing of release checksum manifests.
- No runtime application behavior was weakened in the reviewed tree. The local web server, OAuth helpers, provider API clients, and frontend JavaScript retain the same security posture or add rationale comments/docstrings explaining the invariants they support.
- The notable code-level hardening moves the Miro provider trust boundary from policy-only reliance toward explicit HTTPS origin, pagination, resource-host, and `trust_env = False` enforcement.
- The release-integrity signing path is detached from installation: it signs the `SHA256SUMS` manifest, does not modify the `.zip` or `.skill` archives, keeps private keys outside the repository, and adds ignore rules for private-key-like paths.

**Key Findings:**
- **No publishable credential leak was found:** Exact scans for local `.env` credential and board values found zero matches in reachable refs. Broad token, private-key, API-key, personal-email, and local-path searches found only placeholders, variable names, documentation, intended public URLs, and test/mock values.
- **Reachable publication refs are narrow:** The reviewed local checkout exposed `HEAD` and `refs/heads/main`, with no tags or extra refs.
- **Ignored local artifacts are appropriately excluded:** `.env`, `.ai/`, `.migration-runs/`, `dist/`, caches, logs, PID files, generated `.lucid` files, and similar local outputs are ignored and excluded from the skill packaging path.
- **Local web security posture remains appropriate for the project scale:** The web console binds to localhost, validates Host headers, advertises localhost OAuth callbacks, uses a per-process write token for mutating routes, validates OAuth `state`, and constrains static file serving to the static asset directory.
- **OAuth and token handling remain consistent with the documented local-tool model:** Tokens are written to the user-owned gitignored `.env` file, are not exposed through the status API, and are used only for explicit Miro extraction and Lucid upload/verify/trash flows initiated by the local user.
- **Dependency floors were reviewed against current advisories:** `requirements.txt` requires `requests>=2.32.4` and `python-dotenv>=1.2.2`, addressing the reviewed advisory floors for `requests` GHSA-9hjg-9r4m-mvj7 / CVE-2024-47081 and `python-dotenv` GHSA-mf9w-mj56-hr94 / CVE-2026-28684. Runtime dependencies are not vendored, so local environments should reinstall or upgrade from `requirements.txt`.
- **Miro bearer-token forwarding is constrained:** Project-created Miro request sessions disable ambient environment trust with `trust_env = False`. Miro API pagination URLs must remain on the configured HTTPS Miro API origin before bearer tokens are sent. Authenticated binary resource fetches are limited to the configured API host plus explicit `MIRO_ALLOWED_RESOURCE_HOSTS`; untrusted image URLs are preserved as URL-only assets and reported as uncached instead of receiving the bearer token.
- **Release packaging includes integrity metadata without changing installability:** `make package-skill` emits a canonical `.zip`, a byte-identical `.skill` alias, and a timestamped `SHA256SUMS` manifest. Optional maintainer signing signs the checksum manifest through `openssl dgst -sha256 -sign` using a private key path supplied at release time; the private key is not stored in the repository, and private-key-like paths are ignored.
- **Composed source snapshots reduce stale-bundle risk:** the package builder regenerates `references/source/` from tracked project files at package time, excludes `skills/` to avoid recursion, and filters generated/state/secrets/cache/archive files from the distributable.
- **Support and identity metadata do not introduce sensitive contact data:** The reviewed support additions use GitHub Issues/Pull Requests, GitHub private vulnerability reporting, LinkedIn, and Buy Me a Coffee. No personal email address was added.

**Validation Evidence:**
- Root test suite, run with bytecode and pytest cache disabled: `117 passed`
- `node --check web/static/app.js`: passed
- `python3 -m py_compile scripts/build_skill_zip.py scripts/sign_release_artifacts.py`: passed
- `make package-skill PACKAGE_TIMESTAMP=2026-05-20T21:15:00Z`: passed; reported source hash `e76d838d26a9661087faddde7ac09e02db2e6f6533101e05f1f6b681b61b0509` over 150 files
- Generated `.zip` and `.skill` release artifacts were byte-identical
- `shasum -a 256 -c` verified both generated release artifacts against the generated `SHA256SUMS` manifest
- Exact local `.env` value scan against `HEAD`: zero matches
- Changed-content scan from `69fca1b` to `4d8b05d`: no personal email address, local `/Users/...` path, private-key marker, or unexpected secret-shaped string; matches were expected public URLs, placeholder variable names, and security-document prose

**Administrative Note:**
The source hash in this document's front matter predates the later hardening, packaging, release-integrity, and knowledge-base commits. The current reviewed source hash is recorded in this addendum. Because the hash scope excludes `SECURITY.md`, editing this review text does not itself change the reviewed source hash.

**Publication Caveat:**
The local Git object database contains unreachable pre-squash objects with `.ai/agent-track` memos that mention local filesystem paths and the existence of `.env`-stored credentials. No credential values were found in those unreachable objects. These objects are not reachable from `main` and should not be included by normal ref-based publication such as `git push origin main`. Do not publish a raw working-directory archive or raw `.git` directory.

**Conclusion:**
No real credentials, private board artifacts, customer data, personal email addresses, telemetry, backdoors, or obvious localhost web vulnerabilities were found in the publishable tracked source or reachable Git history. Based on this review, the repository is suitable for normal public publication by Git ref push, assuming the final working tree is clean apart from approved security-document appendices and release artifacts are rebuilt from the reviewed source.
