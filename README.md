<div align="center">

# Miro to Lucidchart Migration Skill & Script

<p>
  <a href="https://miro.com/">
    <img src="docs/assets/miro-ui-mark.svg" alt="Miro" width="42" height="42" />
  </a>
  <span>&nbsp;to&nbsp;</span>
  <a href="https://lucid.co/lucidchart">
    <img src="docs/assets/lucid-ui-mark.svg" alt="Lucidchart" width="42" height="42" />
  </a>
</p>

<p><sub>Independent local utility. Provider marks are used for user orientation and do not imply affiliation, sponsorship, approval, or endorsement.</sub></p>

**A local migration toolkit for teams moving from Miro to Lucidchart.**

<table>
  <tr>
    <td align="center" width="33%">
      <strong>Pipeline Script</strong><br />
      Extracts Miro board data, translates it into Lucid-compatible packages, and preserves local replay artifacts.
    </td>
    <td align="center" width="33%">
      <strong>Local Dashboard</strong><br />
      Runs a localhost browser UI for setup, OAuth, board selection, generation, reports, upload, and retry workflows.
    </td>
    <td align="center" width="33%">
      <strong>Agent Skill</strong><br />
      Helps a desktop AI agent install, inspect, start, troubleshoot, and support the local tool without taking over the browser workflow.
    </td>
  </tr>
</table>

<p>
  <img src="docs/assets/ui-capture.gif" alt="Miro to Lucidchart interactive pipeline UI" width="840" />
</p>

<p><sub>Interactive pipeline UI enables iterative processing, local archiving of both formats, and source-code-driven opportunities to reproduce and refine visual fidelity mismatches.</sub></p>

<hr />

### **Get Started Fast: Ask Your LLM**

> Please find the latest downloadable `.skill` artifact for this skill from <https://github.com/bretthowell/miro-to-lucid/releases/latest>. Walk me through downloading and installing the `.skill` file.

Optional policy/risk check:

> Extract the skill locally and read it. Read the source and let me know if you have any concerns about compatibility with my organization's policies, credential handling, local files, provider terms, or network behavior.

When you are ready, use the skill with a **new** desktop AI agent session (e.g. Claude Co-Work, Claude Code, Codex, Gemini CLI):

> "Use the /miro-to-lucid skill."

<p>
  <a href="https://buymeacoffee.com/bretthowell">
    <img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me A Coffee" width="150" height="41" />
  </a>
</p>

</div>

## Overview
This project is a local Miro-to-Lucidchart migration toolkit: a Python pipeline script, a localhost browser dashboard, and an agent skill for installation and support. It is designed for a single user on a Mac to extract Miro board structure through the Miro API, translate it into Lucid-compatible packages, review local reports, and optionally upload the result through Lucid's import API.

It bypasses lossy visual exports (like SVG) by directly extracting the structural object data from the Miro REST API, translating those objects into the Lucidchart data schema, and using the Lucid Standard Import API to recreate the board natively.

## Quick Start

This project ships two ways. Pick the path that matches how you want to work.

**As an agent skill** (Claude Desktop, Claude Code, Codex, Gemini CLI, or any compatible skill harness):

1. Download the latest release from this repository's GitHub Releases. Each release ships two byte-identical archives - `miro-to-lucid-<version>.zip` (canonical) and `miro-to-lucid-<version>.skill` (alias). Use whichever your harness prefers; if your installer asks for `.skill`, grab the `.skill` directly.
2. Install it into your agent harness - for example, drag the `.skill` file into Claude Desktop, or drop the extracted folder under your harness's local skills directory.
3. Create your Miro and Lucid OAuth apps using [`docs/oauth-app-setup.md`](docs/oauth-app-setup.md).
4. Start a new agent session and ask it to use `/miro-to-lucid`. The skill helps you start the local web console on your Mac, then stays available to answer questions while the browser UI guides the migration.

**As a local Python CLI or web console** (no agent required):

```bash
git clone --depth 1 https://github.com/bretthowell/miro-to-lucid.git
cd miro-to-lucid
python3 -m venv .venv && source .venv/bin/activate
python3 -m pip install -r requirements.txt
cp .env.example .env   # then fill in your Miro and Lucid OAuth app credentials
python3 -m web.server --port 8765   # or: python3 main.py
```

Both paths run entirely on your local Mac. No data leaves your machine without an explicit Lucid upload action.

For step-by-step instructions across all three harnesses, including troubleshooting and how the dual `.zip`/`.skill` artifact works, see [`docs/install.md`](docs/install.md).

## Provider And Use Notice
This is an independent local utility. It is not affiliated with, endorsed by, sponsored by, licensed by, or approved by Miro, Lucid, Lucidchart, or their affiliates. By creating app credentials, authorizing OAuth access, or uploading content, users are responsible for complying with each provider's terms of service, account policies, data handling rules, and access rights for the boards, documents, accounts, and workspaces they use with this software.

The software is provided without warranty, express or implied. The bundled skill is designed so a trusted local or agent harness can inspect, run, verify, and modify the full source. If a user wants additional confidence, the agent should offer to perform an organization-policy risk assessment or a deeper code safety and security review before use.

See [`SECURITY.md`](SECURITY.md) for the current developer security disposition, reviewed source hash, and residual risk statement.

Maintained by [Brett Howell](https://www.linkedin.com/in/bretthowell1/), an independent developer. Project support, bugs, fidelity gaps, and contributions should go through GitHub Issues and Pull Requests. For professional context or direct non-project contact, use LinkedIn.

When `https://github.com/bretthowell/miro-to-lucid` is available, downstream contribution work should use a shallow clone such as `git clone --depth 1 https://github.com/bretthowell/miro-to-lucid.git`. A shallow clone can still create branches and submit pull requests; the bundled skill source snapshot is mainly an offline review and operation fallback.

## Contributing And Releases

Contribution guidance lives in [`CONTRIBUTING.md`](CONTRIBUTING.md). Pull requests should include local test evidence and must not include credentials, tokens, run archives, generated Lucid packages, logs, or private board data.

Security audit appendices and risk reviews are handled as good-faith reviewer opinions. They are not certifications or warranties, but plausible user-harm, credential, data-handling, provider-terms, or enterprise-control concerns should be mitigated, documented as residual risk, or answered clearly.

Before relying on an older bundled security disposition, reviewers should check current dependency advisories against `requirements.txt` and the installed Python packages in their environment. Runtime Python dependencies are not vendored in the repository or the `.skill` archive.

Known engineering defects, fidelity gaps, and intentionally unsupported features are tracked in the skill-resident knowledge base. Start with [`BACKLOG.md`](BACKLOG.md), [`FIDELITY-GAPS.md`](FIDELITY-GAPS.md), and [`UNSUPPORTED.md`](UNSUPPORTED.md).

Downloadable release archives should be generated with `make package-skill` and attached to GitHub Releases. Each run produces both a `.zip` (canonical), a byte-identical `.skill` alias, and a `SHA256SUMS` checksum manifest. Maintainers can optionally sign the checksum manifest for release verification; see [`docs/release-signing.md`](docs/release-signing.md). The current release-signing public key fingerprint is `8d0046f1d1caa34c5d61a24ae3b8959ef098b8f4bc668b22a0d67a62ef95ac1c`. The generated `dist/` directory is intentionally ignored by git.

## Contact And Support

- Project bugs, feature requests, and fidelity gaps: use GitHub Issues.
- Contributions: open a Pull Request and follow [`CONTRIBUTING.md`](CONTRIBUTING.md).
- Security-sensitive reports: use GitHub private vulnerability reporting if enabled for this repository.
- Professional contact: [Brett Howell on LinkedIn](https://www.linkedin.com/in/bretthowell1/).
- Support ongoing maintenance: [Buy Me a Coffee](https://buymeacoffee.com/bretthowell).

Please do not include OAuth tokens, `.env` files, migration archives, private board data, generated Lucid packages, screenshots of confidential boards, or provider credentials in public issues or pull requests.

## Architecture
The application acts as a local ETL (Extract, Transform, Load) pipeline:
1. **Extract (Miro):** Uses the Miro v2 REST API to fetch paginated JSON representations of all objects (shapes, sticky notes, connectors, text) on a user-selected board.
2. **Transform (Translator):** Maps Miro object types, styles, and coordinates to their Lucid equivalents.
3. **Load (Lucid):** Packages the translated JSON, cached images, and local fidelity report into a `.lucid` archive workflow, then uploads via the Lucid Standard Import API only when a live run is requested.

## Usage Guide
This script is designed to be run locally by an end-user on a Mac via the terminal (requires Python 3).

1. **Setup:** Install dependencies (`pip install -r requirements.txt`). Ensure you have client credentials configured (e.g., via a `.env` file) for both Miro and Lucid OAuth apps.
   - `MIRO_CLIENT_ID`
   - `MIRO_CLIENT_SECRET`
   - `LUCID_CLIENT_ID`
   - `LUCID_CLIENT_SECRET`
   - Optional: `LUCID_ACCESS_TOKEN` (written automatically after successful Lucid OAuth)
   - Optional: `OAUTH_REDIRECT_HOST`, `OAUTH_REDIRECT_PORT`, `MIRO_ALLOWED_RESOURCE_HOSTS`, `LUCID_DOCUMENT_JSON_SAFE_LIMIT_BYTES`, `MIGRATION_RUNS_DIR`
2. **Execution:** Run `python3 main.py` in your terminal.
3. **Authentication Flow:**
   - The script spins up a temporary local web server.
   - Your default web browser will open to prompt you to log into Miro and grant the script access to read your boards.
   - Upon success, it will redirect back to the local server to capture the access token.
   - The browser will then prompt you to log into Lucidchart to grant write access.
   - Upon success, the script captures the Lucid access token and closes the local server.
4. **Selection Flow:**
   - The terminal will display a list of your available Miro boards. You will be prompted to select the ID or number of the board you wish to migrate.
   - The terminal will prompt you for an optional destination folder in Lucidchart (or default to the root of your documents).
5. **Automation:** The script takes over, downloading the Miro data, translating it, and uploading it to Lucidchart. It will display a progress bar or status updates in the terminal.
6. **Completion:** Upon success, the terminal will print a direct URL to your newly created Lucidchart document.

### Local Web Service

Phase 002 adds a localhost-only web API and smoke-test page:

```bash
python3 -m web.server --port 8765
```

Open `http://localhost:8765/`. OAuth callbacks are always advertised as `http://localhost:<port>/auth/<provider>/callback`, and the server refuses non-`localhost` bind hosts. See [`docs/user-web-console.md`](docs/user-web-console.md) and [`docs/oauth-app-setup.md`](docs/oauth-app-setup.md).

### Noninteractive Options

For deterministic demos and local automated tests, the CLI also supports:

```bash
python3 main.py --board-id <miro-board-id> --destination-folder <lucid-folder-id> --auto-chunk --manual-oauth
```

`--destination-folder` is optional and is passed to Lucid as a best-effort `parent` value. `--auto-chunk` accepts automatic spatial chunking for boards that exceed the configured Lucid safe payload limit. The script always prints the OAuth authorization URL before attempting login. `--manual-oauth` prevents automatic browser opening, so you can paste the printed URL into the browser/profile with the correct account. After login, either let the browser complete the localhost callback and press Enter in the terminal, or paste the full final localhost callback URL back into the terminal prompt.

For local validation without a Lucid upload:

```bash
python3 main.py --board-id <miro-board-id> --dry-run-output ./dry-run-output --manual-oauth
```

Dry-run mode still extracts from Miro unless `--miro-replay-dir` is provided. It writes generated `.lucid` archive(s) and a `migration-report.md` warning report, then skips Lucid authentication and upload.

Every generation run also writes a persistent, gitignored run archive under `MIGRATION_RUNS_DIR` (default `.migration-runs`). The run archive contains replayable Miro payloads, generated Lucid `document.json`, generated `.lucid` archive(s), a manifest, and an ASCII fidelity report. The CLI prints the same report, so logs contain the checklist as well. Use the saved `source-miro` directory to iterate locally without calling Miro again:

```bash
python3 main.py --miro-replay-dir .migration-runs/<run-id>/source-miro --dry-run-output ./dry-run-output --auto-chunk
```

Live Lucid upload should be treated as a final acceptance check after local replay/fidelity reports meet expectations, not as the debugging loop.

The `Makefile` wraps these live runs with stable log paths under `MAKE_TEST_TEMP_DIR` from `.env`:

```bash
make dry-run BOARD_ID=<miro-board-id>
make e2e BOARD_ID=<miro-board-id>
make replay-latest
```

You can also add `MIRO_BOARD_ID=<miro-board-id>` to `.env` to avoid repeating it. Current logs are recorded in `latest-dry-run-log.txt` and `latest-e2e-log.txt` under the temp base.
For a final upload, `VERIFY_UPLOAD=1 make e2e TITLE_SUFFIX=" $(date +%Y%m%dT%H%M%S)"` performs read-only Lucid metadata/content checks after the import. By default, a successful live run tries to trash the previously recorded migration upload after the replacement exists. Set `KEEP_PREVIOUS_UPLOAD=1` to retain old Lucid test documents.

Build a timestamped Claude Skill distributable with:

```bash
make package-skill
```

Each package run writes both `dist/miro-to-lucid-1.0.0-<UTC timestamp with ':' replaced by '-'>.zip` and a byte-identical `dist/miro-to-lucid-1.0.0-<UTC timestamp with ':' replaced by '-'>.skill`, plus a matching `SHA256SUMS` manifest. It records the latest paths in `dist/latest-miro-to-lucid-zip.txt`, `dist/latest-miro-to-lucid-skill.txt`, and `dist/latest-miro-to-lucid-checksums.txt`. The `.zip` is the canonical release artifact and continues to work with every existing tool. The `.skill` is the same archive renamed for direct install into Claude Desktop / Claude Code, which expect that extension.

For replaying saved Miro API payloads without calling Miro:

```bash
python3 main.py --miro-replay-dir ./fixtures/miro-board --dry-run-output ./dry-run-output --auto-chunk
```

The replay directory supports:

- `board.json` or `metadata.json` for optional board metadata.
- `items.json` or `board_items.json` for board items. This file is required.
- `connectors.json` or `board_connectors.json` for optional connectors.
- `images/` for cached Miro image bytes referenced by `imageRef` in image items.

Each replay file can contain either a raw list of records, an API-style object with a `data` list, or a list of captured API pages where each page has a `data` list.
`tests/fixtures/miro-connector-board` is a reusable connector replay fixture for local validation of line type, endpoint, cap, caption, and joint mapping.

### Local Tests

The test suite uses mocked HTTP/session objects and synthetic fixtures. It does not require live Miro or Lucid accounts:

```bash
python3 -m pytest
```

### Lucid Import Reference

Future translator changes should consult [`docs/APIs/lucid-standard-import-reference.md`](docs/APIs/lucid-standard-import-reference.md). It summarizes the official Lucid Standard Import shape/style/line facts that affect `translator/shape_mapper.py`, `translator/style_mapper.py`, and `translator/core.py`.
The companion API notes in [`docs/APIs/lucid.md`](docs/APIs/lucid.md) and [`docs/APIs/miro.md`](docs/APIs/miro.md) describe the upload, verification, trash, image, and connector behaviors the code currently relies on.

### Development Roadmap

Developer-facing planning and implementation records live under [`docs/development/`](docs/development/). Start with the phase 001 retrospective for completed CLI/archive/fidelity work, then the phase 002 web service plan, the web console API contract, the phase 003 UI/UX and release-readiness plan, and the phase 004 future roadmap.

## Module Structure & Signatures

The codebase is broken down into discrete modules to manage complexity. These modules now contain the first implementation and local TDD harness.

### `main.py`
The primary entry point that orchestrates the overall flow.
- `def main() -> None:` Initializes authentication, prompts the user for board selection, and triggers the extraction, translation, and packaging sequence.

### `auth/` (Authentication Flow)
Handles OAuth 2.0 flows using a local web server to capture redirect callbacks.
- `local_server.py`
  - `class OAuthServer:` A temporary HTTP server to capture authorization codes.
  - `def start_server(port: int) -> str:` Starts the server and blocks until an auth code is received.
- `miro_auth.py`
  - `def get_miro_authorization_url() -> str:` Generates the login URL.
  - `def exchange_miro_code_for_token(code: str) -> str:` Trades the code for a Bearer token.
- `lucid_auth.py`
  - `def get_lucid_authorization_url() -> str:` Generates the login URL.
  - `def exchange_lucid_code_for_token(code: str) -> str:` Trades the code for a Bearer token.

### `miro/` (Extraction)
Interacts with the Miro API to pull down board data.
- `client.py`
  - `class MiroClient(token: str):` Wrapper for API requests.
  - `def list_boards(self) -> List[dict]:` Fetches available boards for the user.
  - `def get_board_items(self, board_id: str) -> List[dict]:` Iterates through paginated endpoints to fetch all board items.
  - `def get_board_connectors(self, board_id: str) -> List[dict]:` Iterates through Miro connectors separately from board items.
  - `def get_binary(self, path_or_url: str) -> tuple[bytes, str]:` Fetches authenticated image bytes for durable replay/import.
- `extractor.py`
  - `def extract_board(client: MiroClient, board_id: str) -> MiroBoardModel:` Orchestrates the fetching and parses JSON into internal Miro models.
- `models.py`
  - Data classes/Pydantic models representing Miro objects (e.g., `MiroStickyNote`, `MiroShape`, `MiroConnector`, `MiroBoardModel`).

### `translator/` (Transformation)
The core logic for mapping Miro schema to Lucid schema.
- `core.py`
  - `def translate_board(miro_board: MiroBoardModel) -> LucidDocumentModel:` The main translation pipeline mapping a full board.
- `shape_mapper.py`
  - `def map_type(miro_type: str, miro_style: dict) -> str:` Determines the closest Lucid shape equivalent.
  - `def translate_shape(miro_item: MiroShape) -> LucidShape:` Translates content and structure.
- `style_mapper.py`
  - `def translate_colors(miro_fill: str, miro_stroke: str) -> dict:` Translates hex/rgba and opacity.
  - `def translate_text_style(miro_style: dict) -> dict:` Maps font families, sizes, and alignment.
- `coordinate_mapper.py`
  - `def translate_bounds(miro_position: dict, miro_geometry: dict) -> dict:` Calculates the top-left X/Y, width, and height for Lucid's bounding box.

### `lucid/` (Loading & Packaging)
Interacts with the Lucid API and constructs the necessary `.lucid` archive.
- `models.py`
  - Data classes/Pydantic models representing the `document.json` schema (e.g., `LucidDocumentModel`, `LucidPage`, `LucidShape`, `LucidLine`).
- `builder.py`
  - `def build_document_json(document: LucidDocumentModel) -> str:` Serializes the Lucid object model into the exact JSON string required.
- `packager.py`
  - `def create_lucid_archive(document_json: str, output_path: str) -> str:` Creates a ZIP file containing the `document.json`, renamed to `.lucid`.
- `client.py`
  - `class LucidClient(token: str):` Wrapper for API requests.
  - `def upload_document(self, archive_path: str, title: str, folder_id: Optional[str] = None) -> str:` Posts the standard import file to the Lucid API and returns the new document URL.
  - `def get_document(self, document_id: str) -> dict:` Performs read-only metadata verification.
  - `def get_document_contents(self, document_id: str) -> dict:` Performs read-only content count verification.
  - `def trash_document(self, document_id: str) -> None:` Moves superseded migration test uploads to Lucid trash when safe.

## Source Metadata

```yaml
source_version: "1.1.0-2026-05-21T02:20:22Z"
current_published_release: "v1.0.0"
release_page: "https://github.com/bretthowell/miro-to-lucid/releases/tag/v1.0.0"
release_commit: "e71ec5ecb1d876bd2179658511ff774a546a5b7f"
signed_distribution_version: "1.0.0-2026-05-20T20-55-00Z"
```
