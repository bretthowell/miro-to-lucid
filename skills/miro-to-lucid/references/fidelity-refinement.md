# Fidelity Refinement Reference

Use this when improving generated Lucid output after a user reports visual mismatch.

## Non-Negotiables

- Stay local until the generated output is good enough for one live Lucid review.
- Do not repeatedly upload while debugging.
- Preserve cached source snapshots and generated outputs so comparisons can be repeated.
- Every generation run should produce a report that explains what passed, warned, failed, or was approximated.

## Evidence To Compare

Source:

- `.migration-runs/<run-id>/source-miro/board.json`
- `.migration-runs/<run-id>/source-miro/items.json`
- `.migration-runs/<run-id>/source-miro/connectors.json`

Generated:

- `.migration-runs/<run-id>/generated-lucid/*.lucid`
- generated Lucid document JSON inside the package
- `.migration-runs/<run-id>/migration-report.txt`

## Failure Classes

Classify before patching:

- content: missing or wrong text, labels, card fields, image placeholders.
- color: fill, stroke, text color, sticky note color, opacity.
- shape: wrong primitive, missing frame/card/table/kanban fallback.
- size: width/height/scaling/aspect errors.
- position: center vs top-left conversion, parent-relative offsets, frame/group containment.
- design choice: unsupported placeholders, warning styles, manual-migration affordances.
- mappings: Miro type/style to Lucid shape/style model.
- payload: chunking/rejection around Lucid import size limits.

## Likely Edit Points

- `translator/coordinate_mapper.py`: origin conversion, parent offsets, bounds, grouping position.
- `translator/style_mapper.py`: colors, borders, font style, opacity.
- `translator/shape_mapper.py`: Miro type to Lucid primitive/fallback mapping.
- `translator/core.py`: item filtering, unsupported handling, connector translation orchestration.
- `lucid/builder.py`: generated Standard Import object layout.
- `migration_report.py`: visible checklist/report output.
- `tests/test_translation_lucid.py`: focused local parity tests.
- `tests/test_analyzer.py`: report/analyzer expectations.

## Local Loop

1. Pick one cached run.
2. Run replay generation:

```bash
make replay-latest
```

or:

```bash
python3 main.py --miro-replay-dir .migration-runs/<run-id>/source-miro --dry-run-output /private/tmp/middleware-miro-lucid-make/dry-run-output --auto-chunk
```

3. Inspect source and generated JSON.
4. Add a failing test for the smallest class of mismatch.
5. Patch the relevant mapper/builder/report code.
6. Run:

```bash
pytest
```

7. Repeat locally until parity is acceptable.
8. Ask before doing one live upload.

## Expected Reporting

Reports should be readable in plain text and through the web UI. They should clearly state:

- source counts and generated counts.
- skipped items and reasons.
- approximations and compatibility limits.
- unsupported fallback counts.
- payload chunking/rejection behavior.
- remote calls used or not used.

Avoid silent degradation.
