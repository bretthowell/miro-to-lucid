# Workflow & Edge Cases

This document describes the logical routing and edge-case handling for the middleware script.

## 1. The 1.5MB Payload Limit Workflow
If the actual compact Lucid `document.json` exceeds the configured safe limit, which defaults to 1.5MB:

1. **Halt & Warn:** The script pauses and prints a warning to the terminal: "Warning: This board is too large to migrate in a single pass (exceeds Lucid's 1.5MB API limit)."
2. **Evaluation:** The script runs the `can_spatially_chunk()` algorithm to see if the board has distinct, non-overlapping visual clusters.
3. **Prompt User:**
   - **Option A (Proceed with Auto-Chunking):** "We detected distinct regions. Would you like the script to split this migration into {N} separate Lucid documents based on spatial groupings? (Y/N)"
   - **Option B (Reject/Manual Override):** "If No, please return to Miro, duplicate this board, and manually delete sections to create smaller chunks."
4. **Bifurcation:**
   - If **Y**: Execute `perform_spatial_chunking()`, iterate Translation and Loading for each chunk, producing up to five temporary Lucid documents.
   - If **N**, if `can_spatially_chunk()` returns **False**, or if more than five chunks are needed: Reject the import. "Migration aborted. The board layout prevents automated chunking. Please manually split your Miro board and try again."
   - If a connector spans two chunks, drop that connector and emit a warning to the user.
   - If a single frame encloses otherwise separable child clusters, duplicate/drop that enclosing frame per chunk rather than rejecting solely because of the frame.

## 2. Unsupported Widget Workflow
When Miro returns a native widget or unknown item that has geometry but no direct Lucid equivalent:

1. **Translation Fallback:** `translator.shape_mapper` catches the type.
2. **Source-Specific Approximation:** Known source types such as `card`, `kanban`, `image`, `doc_format`, `stamp`, `widgets_stack`, `spinner`, `alignment_scale`, and `people` preserve geometry, color, visible text when it is source text, and custom metadata where available.
3. **No Invented Labels:** Approximation labels such as "Miro card" are not emitted into the visible Lucid document. The report and Lucid notes/custom data carry the migration caveat instead.
4. **Generic Placeholder:** Only unknown or unimplemented item classes receive the explicit `[Unsupported Miro Element: Manual Migration Required]` text.
5. **Logging:** Every approximation or placeholder is reflected in the CLI/report checklist, including source type counts.

## 3. Lucid "Create-Only" Workflow
Because the Lucid API cannot update documents:

1. **Enforced Naming:** Every import request forces the suffix ` [MIGRATION TEMP - PLEASE REVIEW]`.
2. **Error Handling:** If an API failure occurs during a chunked upload (e.g., chunk 2 of 3 fails), the script does *not* attempt to resume or patch the existing document. It alerts the user that partial chunks were created and preserves the local run archive for replay.
3. **Superseded Upload Cleanup:** After a new live upload succeeds, the script reads prior run manifests and attempts to move the previously recorded migration upload to Lucid trash. This happens only after the replacement URL exists. Pass `--keep-previous-upload` or `KEEP_PREVIOUS_UPLOAD=1 make e2e` to disable cleanup.
4. **Read-Only Verification:** Pass `--verify-upload` or `VERIFY_UPLOAD=1 make e2e` to call Lucid metadata/content endpoints after upload and write `post-upload-verification.json` beside the run artifacts. This checks document reachability and shape/line counts; it does not prove exact renderer fidelity.

## 4. Dry Run Workflow
When `--dry-run-output <path>` is provided:

1. The script executes extraction, translation, size analysis, chunking, and `.lucid` packaging.
2. The script writes the generated `.lucid` archive(s) and a `migration-report.md` warning report to the local output path.
3. The script writes a persistent run archive under `MIGRATION_RUNS_DIR` containing `source-miro`, `generated-lucid`, `manifest.json`, and `migration-report.txt`.
4. The CLI prints the same ASCII checklist that is written to the report, so the log captures what did and did not migrate.
5. The script skips Lucid authentication and does not call the Lucid import API.
6. If the output path ends with `.lucid` and multiple chunks are generated, the files are named with `-part-N.lucid` suffixes next to the requested path.

## 5. Miro Replay Workflow
When `--miro-replay-dir <path>` is provided:

1. The script bypasses Miro authentication and Miro API calls.
2. The script loads saved JSON payloads from the replay directory.
3. The directory must contain `items.json` or `board_items.json`.
4. The directory may contain `board.json` or `metadata.json`.
5. The directory may contain `connectors.json` or `board_connectors.json`.
6. The directory may contain an `images/` subdirectory for cached image bytes.
7. Replay files may be raw record lists, API-style objects with `data`, or lists of captured API pages with `data`.
8. `make replay-latest` reuses the latest persistent archive and writes logs under the stable make temp directory.
