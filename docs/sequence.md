# Sequence Diagram

This outlines the successful "happy path" and standard user interactions.

1. **Initialization:** User executes `python3 main.py`.
2. **Authentication:**
   - Script starts local server.
   - Browser opens Miro Auth -> User logs in -> Server captures token.
   - Browser opens Lucid Auth -> User logs in -> Server captures token.
3. **Selection:**
   - Script queries `GET /v2/boards` (Miro).
   - Terminal displays list. User selects a Board ID.
4. **Extraction:**
   - Script queries `GET /v2/boards/{id}/items` iteratively to pull all objects.
5. **Analysis (Pre-Flight Check):**
   - Script passes objects to `miro.analyzer`.
   - Script calculates estimated translated payload size.
   - *If < 1.5MB:* Proceed to Translation.
   - *If > 1.5MB:* Trigger Size Limitation Workflow (see `workflow.md`).
6. **Translation:**
   - `translator.core` iterates through objects.
   - Coordinates translated to Top-Left.
   - Types mapped to standard Lucid shapes.
   - Unsupported types mapped to placeholder rectangles.
7. **Packaging:**
   - `lucid.packager` builds `document.json` in memory.
   - Validates JSON structure.
   - Compresses into `import.lucid`.
8. **Loading:**
   - `lucid.client` executes `POST /documents` with `import.lucid`.
   - Document title set to `{Miro_Board_Name} [MIGRATION TEMP - PLEASE REVIEW]`.
9. **Completion:**
   - Script parses Lucid API response.
   - Prints direct URL to terminal.
   - Instructs user to review, rename, and move the document.