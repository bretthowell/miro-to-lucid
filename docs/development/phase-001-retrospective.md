# Phase 001 Retrospective: CLI Migration Engine

Last updated: 2026-05-19

Phase status: LOCKED. Phase 001 is the completed CLI migration engine baseline. Any future changes should be tracked as new phase work or explicit maintenance amendments.

This document records what has already been built in the first implementation phase. It is intentionally written as an OKR-style checklist so future developers and agents can quickly distinguish completed behavior from remaining product work.

Status legend:

- `[DONE]` Implemented in source code and covered by local tests where practical.
- `[PARTIAL]` Implemented with known operating limits.
- `[KNOWN GAP]` Explicitly not solved in phase 001.

## Objective 1: Establish A Local Miro-To-Lucid ETL Pipeline

Build the core command-line migration path that extracts a Miro board, translates it into Lucid Standard Import JSON, packages it as a `.lucid` archive, and optionally uploads it to Lucidchart.

Key results:

- `[DONE]` Configuration is loaded from `.env` and process environment via `config.py`.
- `[DONE]` Miro OAuth authorization-code flow is implemented with a local callback server.
- `[DONE]` Lucid OAuth authorization-code flow is implemented with a local callback server.
- `[DONE]` OAuth URLs are always printed to the terminal before any browser-opening attempt.
- `[DONE]` `--manual-oauth` supports the browser/profile mismatch case by allowing the user to paste the final callback URL.
- `[DONE]` Lucid access tokens are persisted to `.env` after a successful Lucid OAuth exchange.
- `[DONE]` `--force-lucid-oauth` allows a stored Lucid token to be refreshed intentionally.
- `[DONE]` Miro board listing is available when a board ID is not provided.
- `[DONE]` Miro extraction fetches board metadata, paginated board items, paginated connectors, and authenticated image bytes when available.
- `[DONE]` Lucid packaging creates valid `.lucid` ZIP archives with `document.json` and cached image files where applicable.
- `[DONE]` Lucid upload posts Standard Import files and returns a direct Lucid document URL.
- `[DONE]` Imported Lucid documents are forcibly named with the migration temporary suffix so users understand the output requires review.

Evidence:

- Main orchestration: `main.py`
- Miro API wrapper: `miro/client.py`
- Lucid API wrapper: `lucid/client.py`
- OAuth callback server: `auth/local_server.py`
- Lucid package creation: `lucid/packager.py`

## Objective 2: Preserve A Local Replayable Archive For Every Run

Make it possible to rerun translation and packaging without repeatedly calling Miro or Lucid.

Key results:

- `[DONE]` Every generation run creates a persistent run directory under `MIGRATION_RUNS_DIR`, defaulting to `.migration-runs`.
- `[DONE]` Each run archive contains `source-miro/board.json`, `source-miro/items.json`, and `source-miro/connectors.json`.
- `[DONE]` Cached Miro image bytes are preserved under `source-miro/images/` when available.
- `[DONE]` Each run archive contains generated Lucid `document.json` and `.lucid` artifacts under `generated-lucid/`.
- `[DONE]` Each run archive contains `manifest.json`.
- `[DONE]` Live uploads write `upload-results.json`.
- `[DONE]` `latest-run.txt` points to the latest persistent run archive.
- `[DONE]` `--miro-replay-dir` bypasses Miro authentication and Miro API calls.
- `[DONE]` `make replay-latest` regenerates local artifacts from the latest cached source snapshot.
- `[DONE]` Stable Makefile log paths are written under `MAKE_TEST_TEMP_DIR`.

Evidence:

- Archive writer: `main.py`
- Source snapshot writer: `migration_report.py`
- Replay loader: `miro/replay.py`
- Makefile targets: `Makefile`

## Objective 3: Build A Mechanistic Local TDD Harness

Keep all ordinary development and parity iteration local, with mocked HTTP behavior and replay fixtures.

Key results:

- `[DONE]` Tests run locally with `python3 -m pytest`.
- `[DONE]` HTTP calls are mocked in unit tests rather than requiring live Miro/Lucid accounts.
- `[DONE]` CLI parsing, OAuth flows, replay mode, dry-run mode, upload retry behavior, report generation, and upload verification behavior are covered.
- `[DONE]` Translator behavior is covered for shapes, text, sticky notes, frames, connectors, images, source-specific approximations, and Lucid JSON validation.
- `[DONE]` Spatial chunking behavior is tested.
- `[DONE]` Connector behavior has a reusable replay fixture in `tests/fixtures/miro-connector-board`.
- `[DONE]` Latest known local suite result: `86 passed`.

Evidence:

- Test config: `pytest.ini`
- CLI tests: `tests/test_main_cli.py`
- Translation/Lucid tests: `tests/test_translation_lucid.py`
- Miro extraction tests: `tests/test_miro_client_extractor.py`
- Chunking tests: `tests/test_analyzer.py`

## Objective 4: Translate Miro Objects Into Lucid Standard Import Primitives

Provide broad first-pass visual/content preservation while explicitly reporting the cases where Lucid cannot natively represent a Miro object.

Key results:

- `[DONE]` Coordinate conversion maps Miro center-origin geometry to Lucid top-left bounding boxes.
- `[DONE]` Parent-relative Miro item positions are converted into absolute Lucid positions.
- `[DONE]` Frames, shapes, text, sticky notes, connectors, cards, kanban containers, images, stamps, people, and known Miro widget classes are represented.
- `[DONE]` Known Miro-specific widgets are handled as source-specific approximations rather than generic unsupported placeholders.
- `[DONE]` Connector endpoint IDs, line type, stroke, caps, captions, and joints are preserved where Miro exposes those fields.
- `[DONE]` Named Miro color tokens are mapped to concrete Lucid colors where known.
- `[DONE]` Text height and missing geometry fallbacks are inferred conservatively when Miro payloads omit dimensions.
- `[DONE]` Kanban child cards are laid out within the kanban container instead of collapsing to a single point.
- `[PARTIAL]` Rich text and typography are emitted where possible, but final Lucid rendering may normalize fonts, padding, wrapping, and HTML details.
- `[PARTIAL]` Image blocks are durable only when source bytes are cached; otherwise they may depend on external/private source URLs at import/render time.

Evidence:

- Translation core: `translator/core.py`
- Shape mapping: `translator/shape_mapper.py`
- Style mapping: `translator/style_mapper.py`
- Coordinate mapping: `translator/coordinate_mapper.py`

## Objective 5: Enforce Payload Limits And Chunking Rules

Respect the Lucid payload limit while preserving the local-first development loop.

Key results:

- `[DONE]` The generated compact Lucid `document.json` byte size is measured before packaging/upload.
- `[DONE]` The default safe limit is 1.5 MB.
- `[DONE]` The default hard limit is 2.0 MB.
- `[DONE]` Oversized boards can be spatially chunked when separable regions are detected.
- `[DONE]` The default maximum chunk count is five.
- `[DONE]` Cross-chunk connector drops are reported.
- `[DONE]` Boards that cannot be spatially chunked safely are rejected rather than silently degraded.
- `[DONE]` `--auto-chunk` enables noninteractive chunk acceptance.

Evidence:

- Analyzer: `miro/analyzer.py`
- CLI chunk orchestration: `main.py`
- Workflow notes: `docs/workflow.md`

## Objective 6: Make Every Run Explain Its Fidelity And Gaps

Give users and developers an ASCII-readable report that says what was represented, what was approximated, and what still needs parity work.

Key results:

- `[DONE]` Each run writes `migration-report.txt` into the persistent run archive.
- `[DONE]` Dry-run output writes `migration-report.md` beside generated `.lucid` files.
- `[DONE]` The CLI prints the same report so terminal logs preserve the checklist.
- `[DONE]` Reports include source item counts, generated shape counts, connector counts, source type inventory, generated type inventory, and run artifact paths.
- `[DONE]` Reports explicitly distinguish omitted source items, generic unsupported placeholders, source-specific approximations, parent-position failures, sticky-color failures, image durability gaps, and connector-count mismatches.
- `[DONE]` Reports include replay guidance for local iteration.
- `[DONE]` Live reports include Lucid URLs when upload succeeds.

Evidence:

- Report formatter: `migration_report.py`

## Objective 7: Keep Live API Usage Intentional And Bounded

Avoid a remote-service whack-a-mole loop.

Key results:

- `[DONE]` Dry-run mode skips Lucid authentication and upload.
- `[DONE]` Replay mode skips Miro authentication and Miro API calls.
- `[DONE]` `make dry-run`, `make replay-latest`, and `make e2e` provide repeatable command surfaces.
- `[DONE]` `--title-suffix` lets developers create timestamped Lucid upload names without mutating the source board title.
- `[DONE]` `--verify-upload` performs optional read-only Lucid metadata/content checks after upload.
- `[DONE]` Successful replacement uploads can trash the previous recorded migration upload unless `--keep-previous-upload` is set.
- `[DONE]` If Lucid rejects a stored access token before creating a document, the CLI refreshes Lucid OAuth once and retries once.
- `[PARTIAL]` Exact renderer fidelity still requires human review in Lucid.

Evidence:

- Upload/retry/verification orchestration: `main.py`
- Lucid metadata/content/trash calls: `lucid/client.py`
- Makefile wrappers: `Makefile`

## Known Gaps At The End Of Phase 001

- `[KNOWN GAP]` There is no browser-based user interface yet.
- `[KNOWN GAP]` Users still need terminal comfort for setup, OAuth, board selection, dry runs, and uploads.
- `[KNOWN GAP]` There is no local web dashboard for run history, checklists, or status.
- `[KNOWN GAP]` Visual fidelity is not automatically screenshot-compared because Lucid renderer output is only visible after upload.
- `[KNOWN GAP]` Miro-native widgets remain approximations unless future translator work maps more source-specific metadata.
- `[KNOWN GAP]` The tool is currently optimized for a developer/operator workflow, not a non-technical employee workflow.

## Phase 001 Operating Rule That Should Continue

The productive loop is:

1. Acquire once from Miro.
2. Preserve the source snapshot in `.migration-runs`.
3. Iterate locally using replay mode.
4. Read the fidelity report after each generation.
5. Add focused tests for each failure class.
6. Upload to Lucid only when the local report and generated artifact justify a human visual review.
