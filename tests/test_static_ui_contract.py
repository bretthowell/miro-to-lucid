from __future__ import annotations

from pathlib import Path


STATIC_DIR = Path(__file__).resolve().parents[1] / "web" / "static"


def _read(name: str) -> str:
    return (STATIC_DIR / name).read_text(encoding="utf-8")


def test_static_ui_has_no_external_assets_or_hardcoded_callback_ports():
    html = _read("index.html")
    css = _read("styles.css")
    js = _read("app.js")
    combined = "\n".join([html, css, js])

    assert "https://unpkg.com" not in combined
    assert "cdn" not in combined.lower()
    assert "localhost:8000" not in combined
    assert "localhost:8765" not in combined
    assert "127.0.0.1" not in combined


def test_static_ui_uses_phase_two_state_and_write_token_contract():
    js = _read("app.js")
    html = _read("index.html")

    assert 'api("/api/state")' in js
    assert "write_token" in js
    assert "write_token_header" in js
    assert "headers[app.writeTokenHeader] = app.writeToken" in js
    assert "/api/config" in js
    assert "/api/boards" in js
    assert "/api/runs/acquire" in js
    assert 'action.id === "generate"' in js
    assert 'action.id === "upload"' in js
    assert "/verify-upload" in js
    assert "trash-previous" in js
    assert "data-copy-target=\"miro-callback\"" in html
    assert "data-copy-target=\"lucid-callback\"" in html


def test_static_ui_adaptive_polling_and_disconnected_state_are_present():
    js = _read("app.js")
    html = _read("index.html")

    assert "ACTIVE_JOB_STATUSES" in js
    assert "1000" in js
    assert "5000" in js
    assert "scheduleJobPoll" in js
    assert "scheduleStatePoll" in js
    assert "stateRequestFailed" in js
    assert "Engine reconnected" in js
    assert "Engine disconnected" in js
    assert "disconnected-banner" in html


def test_static_ui_preserves_prototype_canvas_structure_and_run_timestamps():
    html = _read("index.html")
    css = _read("styles.css")
    js = _read("app.js")

    assert 'id="viewport"' in html
    assert 'id="canvas-content"' in html
    assert 'id="svg-canvas"' in html
    assert 'class="node-panel node-job"' in html
    assert 'id="system-tray"' in html
    assert 'class="zoom-controls"' in html
    assert 'class="modal-tabs"' in html
    assert "position: absolute" in css
    assert "drawEdges" in js
    assert "runTimestamp" in js
    assert "Updated" in js
    assert "Created" in js


def test_static_ui_refinement_001_topology_sort_and_disclosure():
    html = _read("index.html")
    css = _read("styles.css")
    js = _read("app.js")

    assert 'id="node-config" class="node-panel" style="left: 450px; top: 40px;"' in html
    assert 'id="node-miro" class="node-panel resizable-list"' in html
    assert 'id="node-job-upload" class="node-panel node-job"' in html
    assert 'id="node-miro" class="node-panel resizable-list" style="left: 450px; top: 420px;"' in html
    assert 'id="node-lucid-config" class="node-panel" style="left: 2610px; top: 40px;"' in html
    assert 'id="node-lucid-charts" class="node-panel resizable-list"' in html
    assert 'id="node-lucid-charts" class="node-panel resizable-list" style="left: 2610px; top: 420px;"' in html
    assert "Live Lucid Charts" in html
    assert 'id="tab-system"' in html
    assert 'id="pane-system"' in html
    assert 'id="engine-pill"' in html
    assert 'class="modal-brand"' in html
    assert "Miro Developer App" in html
    assert "Lucid Developer App" in html
    assert "workflow-tags" not in html
    assert 'data-select-all="boards"' in html
    assert 'data-remove-selected="boards"' in html
    assert 'data-select-all="snapshots"' in html
    assert 'data-remove-selected="snapshots"' in html
    assert 'data-select-all="packages"' in html
    assert 'data-remove-selected="packages"' in html
    assert 'data-select-all="lucid"' in html
    assert 'data-remove-selected="lucid"' in html
    assert 'data-clear-jobs="acquire"' in html
    assert 'data-clear-jobs="generate"' in html
    assert 'data-clear-jobs="upload"' in html
    assert 'data-sort-panel="boards"' in html
    assert 'data-sort-panel="snapshots"' in html
    assert 'data-sort-panel="packages"' in html
    assert 'data-sort-panel="lucid"' in html
    assert "Newest first" in html
    assert "Oldest first" in js
    assert ".resizable-list .node-body" in css
    assert "resize: vertical" in css
    assert "row-details" in js
    assert "row-detail-body" in js
    assert "primary-action" in js
    assert "readinessSummary" in js
    assert 'openUnifiedModal("system")' in js
    assert 'openUnifiedModal("welcome")' in js
    assert 'event.target.closest(".modal-tab[data-pane]")' in js
    assert "togglePanelSelection" in js
    assert "removeSelected" in js
    assert "clearJobGroup" in js
    assert "data-select-panel" in js
    assert ".modal-brand" in css
    assert ".welcome-cta" in css
    assert "no affiliation, sponsorship, license, endorsement, or approval" in html
    assert ".notice-footnote" in css
    assert ".select-box" in css
    assert ".list-control" in css
    assert ".disconnected-banner[hidden]" in css
    assert "edge.vertical" in js
    assert "node-package\", to: \"node-job-upload" in js
    assert "node-job-upload\", to: \"node-lucid-charts" in js
