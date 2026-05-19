# System Architecture

The Miro to Lucidchart Middleware operates as an Extract, Transform, Load (ETL) pipeline, executed entirely on the end-user's local machine.

## Components

1. **Auth Module (`auth/`):** Manages local OAuth 2.0 flows. Both Miro and Lucid support instantaneous creation of personal Developer Apps without bureaucratic review, making local token generation seamless for the end-user.
2. **Miro Extraction (`miro/`):** Fetches board contents and connectors via REST API v2 using pagination. Image items are fetched as authenticated binary resources when possible, then cached into the persistent run archive for replay and Standard Import packaging.
3. **Miro Analyzer (`miro/analyzer.py`):** **[NEW]** Evaluates the extracted dataset before translation.
   - Calculates the estimated JSON byte size of the translated output.
   - If the actual compact Lucid `document.json` exceeds the configured safe limit, it triggers a user warning. The default safe limit is 1.5MB, with a 2MB hard limit.
   - Implements "Spatial Chunking" logic to divide the board based on geometric clusters if the user approves.
   - Handles a single enclosing frame by duplicating/dropping it per chunk where child clusters remain separable. Rejects only when child clusters cannot be separated safely or would require more than five chunks.
4. **Translator (`translator/`):** Maps Miro schemas to Lucid schemas.
   - Handles coordinate translation (Miro Center origin -> Lucid Top-Left origin).
   - Maps shapes, sticky notes, text, frames, images, cards, kanban containers, parent groups, layers, and connectors into Lucid Standard Import primitives.
   - Implements source-specific approximations for proprietary Miro widgets without inventing visible labels. Generic warning placeholders are reserved for truly unknown item classes.
   - Preserves connector endpoint IDs, endpoint positions/snap locations, line type, stroke style, caps, captions, and joints when Miro exposes those fields.
5. **Lucid Loader (`lucid/`):** Constructs the `.lucid` ZIP archive and posts it to the Standard Import API.
   - **Temporary Naming:** All created documents are suffixed with `[MIGRATION TEMP - PLEASE REVIEW]`. This aligns with the "Create-Only" nature of the Lucid API, shifting the final verification and placement responsibility to the user.
   - **Post-Upload Verification:** Optional read-only Lucid API checks confirm document reachability and shape/line counts after a live upload.
   - **Superseded Upload Cleanup:** Successful replacement uploads can move the prior recorded migration document to Lucid trash, avoiding duplicate test documents while keeping local archives.
6. **Run Archive (`migration_report.py` and `.migration-runs/`):** Every generation run writes replayable Miro JSON, cached images, generated Lucid JSON/archive files, a manifest, and a CLI-readable fidelity checklist. This is the primary local iteration loop and should be used before any live upload.
