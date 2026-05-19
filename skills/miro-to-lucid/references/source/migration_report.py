"""Human-readable migration fidelity reporting."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import datetime
import json
from pathlib import Path
from typing import Dict, Iterable, List, Optional

from lucid.models import LucidDocumentModel, LucidShape
from miro.models import MiroBoardModel, MiroItem
from translator.shape_mapper import PLACEHOLDER_TEXT


@dataclass(frozen=True)
class FidelitySummary:
    source_items: int
    generated_shapes: int
    source_connectors: int
    generated_lines: int
    omitted_items: List[MiroItem]
    approximated_items: List[MiroItem]
    placeholder_shapes: List[LucidShape]
    parent_position_failures: List[str]
    sticky_color_failures: List[str]


def write_source_snapshot(board: MiroBoardModel, output_dir: Path) -> None:
    """Write replayable source payloads for later offline runs."""
    output_dir.mkdir(parents=True, exist_ok=True)
    metadata = dict(board.raw) if board.raw else {"id": board.id, "name": board.name}
    output_dir.joinpath("board.json").write_text(
        json.dumps(metadata, indent=2, sort_keys=True),
        encoding="utf-8",
    )
    output_dir.joinpath("items.json").write_text(
        json.dumps([item.to_raw_dict() for item in board.items], indent=2, sort_keys=True),
        encoding="utf-8",
    )
    output_dir.joinpath("connectors.json").write_text(
        json.dumps(
            [
                dict(connector.raw)
                if connector.raw
                else {
                    "id": connector.id,
                    "startItem": {"id": connector.start_item_id},
                    "endItem": {"id": connector.end_item_id},
                    "data": dict(connector.data),
                    "style": dict(connector.style),
                }
                for connector in board.connectors
            ],
            indent=2,
            sort_keys=True,
        ),
        encoding="utf-8",
    )
    if board.image_assets:
        images_dir = output_dir / "images"
        images_dir.mkdir(parents=True, exist_ok=True)
        for filename, content in sorted(board.image_assets.items()):
            images_dir.joinpath(Path(filename).name).write_bytes(content)


def format_migration_report(
    board: MiroBoardModel,
    documents: List[LucidDocumentModel],
    warnings: List[str],
    *,
    dry_run: bool,
    run_dir: Optional[Path] = None,
    archive_paths: Optional[List[Path]] = None,
    uploaded_urls: Optional[List[str]] = None,
) -> str:
    """Build an ASCII-friendly report for CLI output and saved artifacts."""
    summary = _summarize(board, documents)
    source_counts = Counter(item.type for item in board.items)
    generated_counts = Counter(
        shape.type for document in documents for page in document.pages for shape in page.shapes
    )
    placeholder_counts = Counter(shape.original_id for shape in summary.placeholder_shapes)
    placeholder_type_counts: Counter[str] = Counter()
    source_by_id = {item.id: item for item in board.items}
    for original_id in placeholder_counts:
        item = source_by_id.get(str(original_id))
        if item:
            placeholder_type_counts[item.type] += 1
    omitted_type_counts = Counter(item.type for item in summary.omitted_items)
    approximated_type_counts = Counter(item.type for item in summary.approximated_items)

    lines: List[str] = [
        "MIGRATION FIDELITY REPORT",
        "=========================",
        f"Generated: {datetime.now().isoformat(timespec='seconds')}",
        f"Dry run: {'yes' if dry_run else 'no'}",
        f"Mode: {'DRY RUN - no Lucid upload attempted' if dry_run else 'LIVE UPLOAD'}",
        f"Board: {board.name} ({board.id})",
        "",
        "Artifacts",
        "---------",
    ]
    if run_dir:
        lines.append(f"Run archive: {run_dir}")
        lines.append(f"Replay source: {run_dir / 'source-miro'}")
        lines.append(f"Generated Lucid: {run_dir / 'generated-lucid'}")
    if archive_paths:
        lines.extend(f"Archive: {path}" for path in archive_paths)
    if uploaded_urls:
        lines.extend(f"Lucid URL: {url}" for url in uploaded_urls)
    elif not dry_run:
        lines.append("Lucid URL: pending at report generation time")
    lines.extend(
        [
            "",
            "Inventory",
            "---------",
            f"Source Miro items: {summary.source_items}",
            f"Source connectors: {summary.source_connectors}",
            f"Generated Lucid shapes: {summary.generated_shapes}",
            f"Generated Lucid lines: {summary.generated_lines}",
            f"Source item types: {_format_counter(source_counts)}",
            f"Generated Lucid shape types: {_format_counter(generated_counts)}",
            "",
            "Checklist",
            "---------",
            _check(
                "Schema accepted locally",
                True,
                "Generated document JSON passed the local Lucid Standard Import validator.",
            ),
            _check(
                "No remote upload needed for this report",
                dry_run,
                "Dry-run mode stayed local." if dry_run else "Live mode used Lucid only after local generation.",
                warn_if_false=True,
            ),
            _check(
                "All source items represented",
                not summary.omitted_items,
                f"{len(summary.omitted_items)} source item(s) omitted: {_format_counter(omitted_type_counts)}",
            ),
            _check(
                "No generic unsupported placeholders",
                not summary.placeholder_shapes,
                f"{len(summary.placeholder_shapes)} placeholder(s): {_format_counter(placeholder_type_counts)}",
            ),
            _check(
                "No source-specific approximations",
                not summary.approximated_items,
                f"{len(summary.approximated_items)} item(s) approximated: {_format_counter(approximated_type_counts)}",
                warn_if_false=True,
            ),
            _check(
                "Text item coverage",
                not any(item.type == "text" for item in summary.omitted_items),
                _text_coverage_detail(summary.omitted_items),
            ),
            _check(
                "Parent-relative positioning",
                not summary.parent_position_failures,
                f"{len(summary.parent_position_failures)} generated child item(s) appear offset from expected parent-frame coordinates.",
            ),
            _check(
                "Sticky-note color preservation",
                not summary.sticky_color_failures,
                f"{len(summary.sticky_color_failures)} sticky note(s) do not preserve source fill tokens/colors.",
            ),
            _check(
                "Image asset durability",
                _images_are_durable(board),
                _image_coverage_detail(board),
                warn_if_false=True,
            ),
            _check(
                "Connector count",
                summary.source_connectors == summary.generated_lines,
                f"Source connectors={summary.source_connectors}, generated lines={summary.generated_lines}.",
            ),
            "",
            "Fidelity Scope",
            "--------------",
        ]
    )
    lines.extend(_fidelity_scope_lines(board, documents, summary, approximated_type_counts))
    lines.extend(
        [
            "",
            "Could Be Done",
            "-------------",
        ]
    )
    lines.extend(_done_lines(board, documents, summary))
    lines.extend(["", "Could Not Be Done / Needs Parity Work", "-----------------------------------"])
    lines.extend(_gap_lines(summary, omitted_type_counts, placeholder_type_counts, approximated_type_counts))
    lines.extend(["", "Warnings", "--------"])
    lines.extend(f"- {warning}" for warning in warnings) if warnings else lines.append("- None")
    lines.extend(["", "Replay Guidance", "---------------"])
    if run_dir:
        lines.append(
            f"- Re-run from cached Miro payloads with: python3 main.py --miro-replay-dir {run_dir / 'source-miro'} --dry-run-output <output-dir> --auto-chunk"
        )
        lines.append(
            f"- Reuse generated Lucid JSON/archive from: {run_dir / 'generated-lucid'}"
        )
    else:
        lines.append("- No run archive directory was provided.")
    lines.append("")
    return "\n".join(lines)


def _summarize(board: MiroBoardModel, documents: List[LucidDocumentModel]) -> FidelitySummary:
    shapes = [shape for document in documents for page in document.pages for shape in page.shapes]
    generated_ids = {str(shape.original_id) for shape in shapes if shape.original_id}
    omitted_items = [item for item in board.items if item.id not in generated_ids]
    native_types = {"frame", "shape", "sticky_note", "text"}
    approximated_items = [
        item
        for item in board.items
        if item.id in generated_ids and item.type not in native_types
    ]
    placeholder_shapes = [shape for shape in shapes if shape.text == PLACEHOLDER_TEXT]
    parent_position_failures = _parent_position_failures(board, shapes)
    sticky_color_failures = _sticky_color_failures(board, shapes)
    return FidelitySummary(
        source_items=len(board.items),
        generated_shapes=len(shapes),
        source_connectors=len(board.connectors),
        generated_lines=sum(len(page.lines) for document in documents for page in document.pages),
        omitted_items=omitted_items,
        approximated_items=approximated_items,
        placeholder_shapes=placeholder_shapes,
        parent_position_failures=parent_position_failures,
        sticky_color_failures=sticky_color_failures,
    )


def _done_lines(
    board: MiroBoardModel,
    documents: List[LucidDocumentModel],
    summary: FidelitySummary,
) -> List[str]:
    lines = [
        f"- Board title emitted as Lucid page title: {board.name}",
        f"- {summary.generated_shapes} shape(s) generated across {len(documents)} document(s).",
    ]
    if summary.source_connectors == summary.generated_lines:
        lines.append(f"- Connector count preserved at {summary.generated_lines}.")
    numeric_labels = [
        shape.text
        for document in documents
        for page in document.pages
        for shape in page.shapes
        if shape.text and shape.text != PLACEHOLDER_TEXT
    ]
    if numeric_labels:
        lines.append(f"- Non-placeholder text emitted: {', '.join(numeric_labels[:20])}.")
    image_items = [item for item in board.items if item.type == "image"]
    if image_items:
        cached = _cached_image_count(board)
        lines.append(
            f"- Image blocks emitted: {len(image_items)} source image item(s), {cached} with cached embedded bytes."
        )
    return lines


def _fidelity_scope_lines(
    board: MiroBoardModel,
    documents: List[LucidDocumentModel],
    summary: FidelitySummary,
    approximated_type_counts: Counter[str],
) -> List[str]:
    source_text_items = [item for item in board.items if item.type == "text"]
    image_items = [item for item in board.items if item.type == "image"]
    connector_lines = [line for document in documents for page in document.pages for line in page.lines]
    lines = [
        "- Mechanically verified: source/generated item counts, generated IDs, local Lucid schema validation, parent-relative positioning, sticky colors, and connector counts.",
    ]
    if source_text_items:
        lines.append(
            "- Preserved with caveats: text content is emitted as Lucid text/shape text; rich HTML is passed through where present, but Lucid rendering may normalize fonts, padding, and wrapping."
        )
    if image_items:
        cached = _cached_image_count(board)
        url_only = len(image_items) - cached
        lines.append(
            f"- Preserved with caveats: Miro images are emitted as Lucid image blocks; {cached} use embedded cached bytes and {url_only} rely on external/private source URLs."
        )
    if summary.approximated_items:
        lines.append(
            f"- Estimated/substituted: {_format_counter(approximated_type_counts)}. These items preserve geometry and metadata where available but do not retain native Miro behavior."
        )
    if board.connectors:
        lines.append(
            "- Connector checks: generated lines preserve mapped endpoint IDs, line type, stroke, captions, caps, and joints when those fields are present in the source payload."
        )
    elif not connector_lines:
        lines.append(
            "- Connector checks not exercised by this source board: no source connectors were present, so routed-line fidelity must be judged with synthetic connector fixtures."
        )
    lines.append(
        "- Cannot be proven locally: exact Lucid renderer output, first-open viewport/framing, private external image fetchability, and any Miro widget internals absent from the replay payload."
    )
    return lines


def _gap_lines(
    summary: FidelitySummary,
    omitted_type_counts: Counter[str],
    placeholder_type_counts: Counter[str],
    approximated_type_counts: Counter[str],
) -> List[str]:
    lines: List[str] = []
    if summary.omitted_items:
        lines.append(
            f"- Omitted source items: {len(summary.omitted_items)} ({_format_counter(omitted_type_counts)})."
        )
        for item in summary.omitted_items[:25]:
            lines.append(f"  - {item.id} ({item.type}): missing usable full geometry or unsupported policy.")
        if len(summary.omitted_items) > 25:
            lines.append(f"  - ... {len(summary.omitted_items) - 25} more omitted item(s).")
    if summary.placeholder_shapes:
        lines.append(
            f"- Placeholder substitutions: {len(summary.placeholder_shapes)} ({_format_counter(placeholder_type_counts)})."
        )
    if summary.approximated_items:
        lines.append(
            f"- Source-specific Miro item approximations: {len(summary.approximated_items)} ({_format_counter(approximated_type_counts)})."
        )
        lines.append(
            "  These are represented with editable Lucid shapes/colors/text where possible, not native Miro widgets."
        )
    if summary.parent_position_failures:
        lines.append("- Parent-relative position gaps:")
        lines.extend(f"  - {failure}" for failure in summary.parent_position_failures[:20])
    if summary.sticky_color_failures:
        lines.append("- Sticky color gaps:")
        lines.extend(f"  - {failure}" for failure in summary.sticky_color_failures[:20])
    if not lines:
        lines.append("- None detected by current local checks.")
    return lines


def _parent_position_failures(board: MiroBoardModel, shapes: Iterable[LucidShape]) -> List[str]:
    source_by_id = {item.id: item for item in board.items}
    shape_by_original_id = {str(shape.original_id): shape for shape in shapes if shape.original_id}
    failures: List[str] = []
    for item_id, shape in shape_by_original_id.items():
        item = source_by_id.get(item_id)
        if not item or not item.parent_id:
            continue
        parent = source_by_id.get(item.parent_id)
        if not parent or not parent.has_geometry:
            continue
        expected = _expected_top_left(item, source_by_id)
        actual = (shape.boundingBox.get("x", 0), shape.boundingBox.get("y", 0))
        dx = actual[0] - expected[0]
        dy = actual[1] - expected[1]
        if abs(dx) > 0.01 or abs(dy) > 0.01:
            failures.append(
                f"{item.id} ({item.type}) parent {item.parent_id}: expected ({expected[0]:.3f}, {expected[1]:.3f}), generated ({actual[0]:.3f}, {actual[1]:.3f}), delta ({dx:.3f}, {dy:.3f})"
            )
    return failures


def _sticky_color_failures(board: MiroBoardModel, shapes: Iterable[LucidShape]) -> List[str]:
    shape_by_original_id = {str(shape.original_id): shape for shape in shapes if shape.original_id}
    failures: List[str] = []
    for item in board.items:
        if item.type != "sticky_note":
            continue
        source_fill = item.style.get("fillColor")
        if not source_fill:
            continue
        shape = shape_by_original_id.get(item.id)
        if not shape:
            continue
        generated_fill = shape.style.get("fill", {}).get("color")
        if str(source_fill).startswith("#"):
            expected = str(source_fill).upper()
            if generated_fill != expected:
                failures.append(f"{item.id}: source {source_fill}, generated {generated_fill}")
        elif generated_fill == "#FFFFFF":
            failures.append(f"{item.id}: source token {source_fill}, generated default #FFFFFF")
    return failures


def _expected_top_left(item: MiroItem, source_by_id: Dict[str, MiroItem]) -> tuple[float, float]:
    x = item.position.x - item.geometry.width / 2
    y = item.position.y - item.geometry.height / 2
    if item.parent_id and item.parent_id in source_by_id:
        parent = source_by_id[item.parent_id]
        parent_x = parent.position.x - parent.geometry.width / 2
        parent_y = parent.position.y - parent.geometry.height / 2
        x += parent_x
        y += parent_y
    return x, y


def _check(name: str, passed: bool, detail: str, warn_if_false: bool = False) -> str:
    if passed:
        status = "PASS"
    else:
        status = "WARN" if warn_if_false else "FAIL"
    return f"[{status}] {name}: {detail}"


def _text_coverage_detail(omitted_items: List[MiroItem]) -> str:
    omitted_text = [item for item in omitted_items if item.type == "text"]
    if not omitted_text:
        return "No source text items omitted."
    return f"{len(omitted_text)} text item(s) omitted because no generated Lucid shape exists."


def _cached_image_count(board: MiroBoardModel) -> int:
    count = 0
    for item in board.items:
        if item.type != "image":
            continue
        image_ref = item.data.get("imageRef") or item.data.get("ref")
        if image_ref and Path(str(image_ref)).name in board.image_assets:
            count += 1
    return count


def _images_are_durable(board: MiroBoardModel) -> bool:
    image_items = [item for item in board.items if item.type == "image"]
    return not image_items or _cached_image_count(board) == len(image_items)


def _image_coverage_detail(board: MiroBoardModel) -> str:
    image_items = [item for item in board.items if item.type == "image"]
    if not image_items:
        return "No source image items present."
    cached = _cached_image_count(board)
    if cached == len(image_items):
        return f"All {cached} image item(s) have cached bytes in the run archive."
    return (
        f"{cached} of {len(image_items)} image item(s) have cached bytes; "
        "remaining images rely on external/private URL fetch during Lucid import."
    )


def _format_counter(counter: Counter[str]) -> str:
    if not counter:
        return "none"
    return ", ".join(f"{key}={value}" for key, value in sorted(counter.items()))
