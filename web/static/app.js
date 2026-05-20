const app = {
  state: null,
  boards: [],
  jobs: new Map(),
  writeToken: null,
  writeTokenHeader: "X-Miro-Lucid-Write-Token",
  stateTimer: null,
  jobTimers: new Map(),
  connected: false,
  hasLoadedState: false,
  stateRequestFailed: false,
  lastOAuth: {},
  sort: {
    boards: "desc",
    snapshots: "desc",
    packages: "desc",
    lucid: "desc",
  },
  hidden: {
    boards: new Set(),
    snapshots: new Set(),
    packages: new Set(),
    lucid: new Set(),
    jobs: new Set(),
  },
  scale: 1,
  pointX: 0,
  pointY: 0,
  panning: false,
  startX: 0,
  startY: 0,
};

const ACTIVE_JOB_STATUSES = new Set(["queued", "running"]);
const TERMINAL_JOB_STATUSES = new Set(["complete", "failed", "cancelled", "needs_auth"]);
const logicalEdges = [
  { from: "node-config", to: "node-miro", jobTypes: ["list_boards", "oauth_start"], vertical: true },
  { from: "node-miro", to: "node-job-acquire", jobTypes: ["acquire_snapshot"] },
  { from: "node-job-acquire", to: "node-archive", jobTypes: ["acquire_snapshot"] },
  { from: "node-archive", to: "node-job-generate", jobTypes: ["generate_package"] },
  { from: "node-job-generate", to: "node-package", jobTypes: ["generate_package"] },
  { from: "node-package", to: "node-job-upload", jobTypes: ["upload_lucid"] },
  { from: "node-job-upload", to: "node-lucid-charts", jobTypes: ["upload_lucid", "verify_upload", "trash_previous_upload"] },
  { from: "node-lucid-config", to: "node-lucid-charts", jobTypes: ["oauth_start"], vertical: true },
];

const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));

function icon(name, classes = "") {
  const className = classes ? ` class="${escapeHtml(classes)}"` : "";
  return `<svg${className}><use href="#icon-${escapeHtml(name)}"></use></svg>`;
}

// Every innerHTML interpolation in this file must route through escapeHtml.
// Other browser origins on this machine can attempt requests against the local
// loopback service; HTML-escaping interpolated values keeps the SPA's origin
// from rendering attacker-supplied markup. See SECURITY.md and
// skills/miro-to-lucid/references/security-invariants.md.
function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function formatDate(value) {
  if (!value) return "unknown";
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return String(value);
  return parsed.toLocaleString([], {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
}

function byteLabel(value) {
  const number = Number(value || 0);
  if (!number) return "0 B";
  const units = ["B", "KB", "MB", "GB"];
  const index = Math.min(Math.floor(Math.log(number) / Math.log(1024)), units.length - 1);
  return `${(number / 1024 ** index).toFixed(index === 0 ? 0 : 1)} ${units[index]}`;
}

function statusBadge(status, label = null) {
  const raw = String(status || "unknown");
  return `<span class="status-badge ${escapeHtml(raw)}">${escapeHtml(label || raw.replaceAll("_", " "))}</span>`;
}

function readinessSummary() {
  if (app.stateRequestFailed) {
    return { status: "fail", label: "Engine disconnected", detail: "The browser cannot reach the local server.", passCount: 0, total: 0 };
  }
  if (!app.connected || !app.state?.server) {
    return { status: "pending", label: "Connecting", detail: "Waiting for the local server.", passCount: 0, total: 0 };
  }
  const checks = app.state?.readiness || [];
  if (!checks.length) {
    return { status: "pending", label: "localhost connected", detail: "No readiness checks were returned.", passCount: 0, total: 0 };
  }
  const passCount = checks.filter((check) => check.status === "pass").length;
  const issueCount = checks.length - passCount;
  if (issueCount) {
    return {
      status: "warn",
      label: "localhost needs setup",
      detail: `${passCount}/${checks.length} readiness checks are green.`,
      passCount,
      total: checks.length,
    };
  }
  return {
    status: "pass",
    label: "localhost ready",
    detail: `All ${checks.length} readiness checks are green.`,
    passCount,
    total: checks.length,
  };
}

function setDot(id, status) {
  const dot = $(`#${id}`);
  if (!dot) return;
  dot.className = "status-dot";
  if (["pass", "present", "connected", "complete", "uploaded", "generated"].includes(status)) {
    dot.classList.add("green");
  } else if (["running", "queued", "pending"].includes(status)) {
    dot.classList.add("pulse");
  } else if (["warn", "warning", "source_only", "missing"].includes(status)) {
    dot.classList.add("yellow");
  } else if (["fail", "failed", "error", "needs_auth", "missing_credentials", "disconnected"].includes(status)) {
    dot.classList.add("red");
  }
}

async function api(path, options = {}) {
  const method = String(options.method || "GET").toUpperCase();
  const headers = {
    Accept: "application/json",
    ...(options.body ? { "Content-Type": "application/json" } : {}),
    ...(options.headers || {}),
  };
  if (method !== "GET" && app.writeToken) {
    headers[app.writeTokenHeader] = app.writeToken;
  }

  const response = await fetch(path, { ...options, method, headers });
  const contentType = response.headers.get("Content-Type") || "";
  const payload = contentType.includes("application/json") ? await response.json() : await response.text();
  if (!response.ok) {
    const message = payload?.error?.message || response.statusText || "Request failed.";
    const error = new Error(message);
    error.payload = payload;
    error.status = response.status;
    throw error;
  }
  return payload;
}

function requestBodyForAction(action, extra = {}) {
  if (action.id === "generate") {
    return { auto_chunk: true, title_suffix: "", dry_run_output: null, ...extra };
  }
  if (action.id === "upload") {
    return {
      destination_folder: null,
      title_suffix: "",
      verify_after_upload: false,
      keep_previous_upload: true,
      force_lucid_oauth: false,
      ...extra,
    };
  }
  if (action.id === "verify_upload" || action.href.endsWith("/verify-upload")) {
    return { urls: null, ...extra };
  }
  if (action.id === "trash_previous" || action.href.endsWith("/trash-previous")) {
    return { urls: extra.urls || [] };
  }
  if (action.id === "connect_miro" || action.id === "connect_lucid") {
    return { force: false, open_browser: false };
  }
  return extra;
}

async function loadState({ silent = false } = {}) {
  try {
    const wasDisconnected = app.stateRequestFailed;
    const state = await api("/api/state");
    app.state = state;
    app.connected = true;
    app.hasLoadedState = true;
    app.stateRequestFailed = false;
    app.writeToken = state.server?.write_token || app.writeToken;
    app.writeTokenHeader = state.server?.write_token_header || app.writeTokenHeader;
    hydrateJobs(state.jobs || []);
    renderAll();
    scheduleStatePoll();
    if (wasDisconnected) systemLog("Engine reconnected.", "success");
    else if (!silent) systemLog("State refreshed.", "success");
  } catch (error) {
    const wasDisconnected = app.stateRequestFailed;
    app.connected = false;
    app.stateRequestFailed = true;
    renderConnection();
    if (!wasDisconnected || !silent) {
      toggleTray(true);
      systemLog(`Engine disconnected: ${error.message || "fetch failed"}`, "error");
    }
    scheduleStatePoll();
  }
}

function hydrateJobs(jobs) {
  for (const job of jobs) {
    app.jobs.set(job.id, job);
    if (ACTIVE_JOB_STATUSES.has(job.status)) scheduleJobPoll(job.id);
  }
}

function scheduleStatePoll() {
  clearTimeout(app.stateTimer);
  const hasActive = Array.from(app.jobs.values()).some((job) => ACTIVE_JOB_STATUSES.has(job.status));
  app.stateTimer = setTimeout(() => loadState({ silent: true }), app.connected && hasActive ? 1000 : 5000);
}

function scheduleJobPoll(jobId) {
  if (app.jobTimers.has(jobId)) return;
  const tick = async () => {
    try {
      const job = await api(`/api/jobs/${encodeURIComponent(jobId)}`);
      app.jobs.set(job.id, job);
      renderJobs();
      renderPipes();
      if (TERMINAL_JOB_STATUSES.has(job.status)) {
        clearTimeout(app.jobTimers.get(jobId));
        app.jobTimers.delete(jobId);
        systemLog(`${job.label || job.type} ${job.status}.`, ["failed", "needs_auth"].includes(job.status) ? "error" : "success");
        await loadState({ silent: true });
        return;
      }
    } catch (error) {
      systemLog(`Job polling failed: ${error.message}`, "error");
    }
    app.jobTimers.set(jobId, setTimeout(tick, 1000));
  };
  app.jobTimers.set(jobId, setTimeout(tick, 1000));
}

function renderAll() {
  renderConnection();
  renderConfig();
  renderReadiness();
  renderBoards();
  renderRuns();
  renderJobs();
  drawEdges();
  renderPipes();
}

function renderConnection() {
  const pill = $("#engine-pill");
  const label = $("#engine-label");
  const banner = $("#disconnected-banner");
  const summary = readinessSummary();
  const dot = pill.querySelector(".status-dot");
  dot.className = "status-dot";
  if (summary.status === "pass") dot.classList.add("green");
  else if (summary.status === "warn") dot.classList.add("yellow");
  else if (summary.status === "fail") dot.classList.add("red");
  else dot.classList.add("pulse");
  label.textContent = summary.label;
  pill.title = `${summary.detail} Click for system status.`;
  if (app.connected && app.state?.server) {
    banner.hidden = true;
  } else if (app.stateRequestFailed) {
    banner.hidden = false;
  } else {
    banner.hidden = true;
  }
}

function renderConfig() {
  const credentials = app.state?.config?.credentials || {};
  setCredentialMask("miro-client-id-mask", credentials.miro_client_id);
  setCredentialMask("miro-client-secret-mask", credentials.miro_client_secret);
  setCredentialMask("lucid-client-id-mask", credentials.lucid_client_id);
  setCredentialMask("lucid-client-secret-mask", credentials.lucid_client_secret);

  const redirect = app.state?.redirect || {};
  $("#miro-callback").textContent = redirect.miro_callback_url || "Unavailable";
  $("#miro-callback-modal").textContent = redirect.miro_callback_url || "Unavailable";
  $("#lucid-callback").textContent = redirect.lucid_callback_url || "Unavailable";
  $("#lucid-callback-modal").textContent = redirect.lucid_callback_url || "Unavailable";

  renderConnectionAction("miro");
  renderConnectionAction("lucid");

  const credentialChecks = app.state?.readiness?.filter((check) => check.id.includes("credentials")) || [];
  const configStatus = credentialChecks.every((check) => check.status === "pass") ? "present" : "missing";
  setDot("dot-config", configStatus);
  setDot("dot-miro", app.state?.connections?.miro?.status || "unknown");
  setDot("dot-lucid-config", app.state?.connections?.lucid?.status || "unknown");
  renderOAuthResult("miro");
  renderOAuthResult("lucid");
}

function setCredentialMask(id, value) {
  const element = $(`#${id}`);
  element.textContent = value?.present ? `Saved: ${value.masked || "present"}` : "Not saved";
}

function renderConnectionAction(provider) {
  const action = app.state?.connections?.[provider]?.actions?.[0];
  const connection = app.state?.connections?.[provider];
  const button = $(`#connect-${provider}`);
  const title = provider[0].toUpperCase() + provider.slice(1);
  button.disabled = !action?.enabled || !app.connected;
  button.textContent = connection?.status === "connected" ? `Reconnect ${title}` : `Connect ${title}`;
  button.title = action?.disabled_reason || "";
}

function renderOAuthResult(provider) {
  const element = $(`#${provider}-oauth-result`);
  const session = app.lastOAuth[provider];
  if (session) {
    element.innerHTML = `
      <strong>${escapeHtml(provider)} OAuth pending.</strong><br>
      Callback: ${escapeHtml(session.callback_url || "")}<br>
      <a class="text-link" href="${escapeHtml(session.authorization_url)}" target="_blank" rel="noreferrer">${escapeHtml(session.authorization_url)}</a>
    `;
    return;
  }
  const connection = app.state?.connections?.[provider];
  element.innerHTML = `${statusBadge(connection?.status || "unknown")} token ${connection?.token_present ? "present" : "not present"}`;
}

function renderReadiness() {
  const list = $("#readiness-list");
  const checks = app.state?.readiness || [];
  const summary = readinessSummary();
  const systemSummary = $("#system-summary");
  if (systemSummary) {
    systemSummary.textContent = summary.detail;
  }
  if (!checks.length) {
    list.innerHTML = `<div class="empty-state">Waiting for local engine checks.</div>`;
    return;
  }
  list.innerHTML = checks.map((check) => `
    <div class="check-item">
      ${statusBadge(check.status)}
      <div>
        <strong>${escapeHtml(check.label)}</strong>
        <div class="item-meta">${escapeHtml(check.detail)}</div>
      </div>
    </div>
  `).join("");
}

function renderBoards() {
  const node = $("#node-miro");
  if (app.state?.connections?.miro?.status !== "connected") {
    node.classList.add("disabled");
  } else {
    node.classList.remove("disabled");
  }
  const list = $("#miro-list");
  if (!app.boards.length) {
    list.innerHTML = `<div class="empty-state">No remote boards loaded.<br>Use the refresh icon to call Miro.</div>`;
    updateSortLabels();
    return;
  }
  const boards = sortItems(
    app.boards.filter((board) => !app.hidden.boards.has(String(board.id))),
    "boards",
    (board) => board.modified_at || board.updated_at || board.created_at || board.name || board.id,
  );
  if (!boards.length) {
    list.innerHTML = `<div class="empty-state">All loaded boards are removed from this view.<br>Refresh boards to bring them back.</div>`;
    updateSortLabels();
    return;
  }
  list.innerHTML = boards.map((board) => {
    const action = board.actions?.find((item) => item.id === "acquire") || defaultAcquireAction();
    return `
      <div class="list-item">
        <label class="select-box" title="Select board">
          <input type="checkbox" data-select-panel="boards" value="${escapeHtml(board.id)}" aria-label="Select ${escapeHtml(board.name || board.id)}">
        </label>
        <div class="item-info">
          <span class="item-name" title="${escapeHtml(board.name || board.id)}">${escapeHtml(board.name || board.id)}</span>
          <details class="row-details">
            <summary>Details</summary>
            <div class="row-detail-body">
              <span class="item-meta">${escapeHtml(board.id)}${board.modified_at ? ` · Modified ${escapeHtml(formatDate(board.modified_at))}` : ""}</span>
              ${board.description ? `<span class="item-meta">${escapeHtml(board.description)}</span>` : ""}
            </div>
          </details>
        </div>
        <div class="item-actions">
          <button class="btn-delicate primary-action" type="button" data-board-id="${escapeHtml(board.id)}" data-board-name="${escapeHtml(board.name || "")}" data-action='${escapeHtml(JSON.stringify(action))}' title="Acquire snapshot" aria-label="Acquire snapshot">${icon("download")}</button>
          ${board.view_link ? `<a class="btn-delicate" href="${escapeHtml(board.view_link)}" target="_blank" rel="noreferrer" title="Open in Miro" aria-label="Open in Miro">${icon("external")}</a>` : ""}
        </div>
      </div>
    `;
  }).join("");
  updateSortLabels();
}

function defaultAcquireAction() {
  return {
    id: "acquire",
    label: "Acquire snapshot",
    method: "POST",
    href: "/api/runs/acquire",
    enabled: true,
    remote_effect: "miro_read",
    requires_confirm: false,
  };
}

function renderRuns() {
  const runs = app.state?.runs || [];
  const snapshots = sortItems(
    runs.filter((run) => run.artifacts?.source_snapshot?.status === "present" && !app.hidden.snapshots.has(run.id)),
    "snapshots",
    (run) => run.updated_at || run.created_at || run.id,
  );
  const packageRuns = sortItems(
    runs.filter((run) => (run.artifacts?.packages || []).some((pkg) => pkg.status === "present") && !app.hidden.packages.has(run.id)),
    "packages",
    (run) => run.updated_at || run.created_at || run.id,
  );
  const lucidRuns = sortItems(
    runs.filter((run) => (run.artifacts?.uploads || []).length && !app.hidden.lucid.has(run.id)),
    "lucid",
    (run) => run.updated_at || run.created_at || run.id,
  );

  $("#archive-list").innerHTML = snapshots.length ? snapshots.slice(0, 12).map(renderSnapshotItem).join("") : `<div class="empty-state">No cached snapshots yet.</div>`;
  $("#package-list").innerHTML = packageRuns.length ? packageRuns.slice(0, 12).map(renderPackageItem).join("") : `<div class="empty-state">Awaiting translation engine output.</div>`;
  $("#lucid-list").innerHTML = lucidRuns.length ? lucidRuns.slice(0, 10).map(renderLucidChartItem).join("") : `<div class="empty-state">No Lucid uploads recorded.</div>`;

  setDot("dot-archive", snapshots.length ? "present" : "missing");
  setDot("dot-package", packageRuns.length ? "present" : "missing");
  setDot("dot-lucid-charts", lucidRuns.length ? "present" : "missing");
  updateSortLabels();
}

function runTimestamp(run) {
  const updated = formatDate(run.updated_at);
  const created = formatDate(run.created_at);
  return `Updated ${updated} · Created ${created}`;
}

function sortItems(items, panel, getValue) {
  const direction = app.sort[panel] || "desc";
  return [...items].sort((left, right) => {
    const leftValue = getValue(left) || "";
    const rightValue = getValue(right) || "";
    const leftTime = Date.parse(leftValue);
    const rightTime = Date.parse(rightValue);
    const comparison = Number.isNaN(leftTime) || Number.isNaN(rightTime)
      ? String(leftValue).localeCompare(String(rightValue))
      : leftTime - rightTime;
    return direction === "asc" ? comparison : -comparison;
  });
}

function updateSortLabels() {
  $$("[data-sort-panel]").forEach((button) => {
    const oldestFirst = app.sort[button.dataset.sortPanel] === "asc";
    const label = oldestFirst ? "Oldest first" : "Newest first";
    button.textContent = label;
    button.title = `Sorted ${label.toLowerCase()}`;
  });
}

function panelCheckboxes(panel) {
  return $$(`input[data-select-panel="${panel}"]`);
}

function togglePanelSelection(panel) {
  const boxes = panelCheckboxes(panel);
  if (!boxes.length) {
    systemLog(`Nothing to select in ${panel}.`, "warn");
    return;
  }
  const shouldSelect = boxes.some((box) => !box.checked);
  boxes.forEach((box) => {
    box.checked = shouldSelect;
  });
  systemLog(`${shouldSelect ? "Selected" : "Cleared selection for"} ${boxes.length} item(s).`);
}

function removeSelected(panel) {
  const boxes = panelCheckboxes(panel).filter((box) => box.checked);
  if (!boxes.length) {
    systemLog(`No selected ${panel} item(s) to remove from this view.`, "warn");
    return;
  }
  for (const box of boxes) {
    app.hidden[panel]?.add(box.value);
  }
  if (panel === "boards") renderBoards();
  else renderRuns();
  systemLog(`Removed ${boxes.length} ${panel} item(s) from this view.`, "success");
}

function clearJobGroup(group) {
  const typeMap = {
    acquire: new Set(["acquire_snapshot"]),
    generate: new Set(["generate_package"]),
    upload: new Set(["upload_lucid", "verify_upload", "trash_previous_upload"]),
  };
  const types = typeMap[group] || new Set();
  let count = 0;
  for (const job of app.jobs.values()) {
    if (types.has(job.type) && !app.hidden.jobs.has(job.id)) {
      app.hidden.jobs.add(job.id);
      count += 1;
    }
  }
  renderJobs();
  renderPipes();
  systemLog(count ? `Cleared ${count} ${group} job entr${count === 1 ? "y" : "ies"} from this view.` : `No ${group} job entries to clear.`, count ? "success" : "warn");
}

function renderSnapshotItem(run) {
  const generate = run.actions?.find((action) => action.id === "generate");
  return `
    <div class="list-item">
      <label class="select-box" title="Select snapshot">
        <input type="checkbox" data-select-panel="snapshots" value="${escapeHtml(run.id)}" aria-label="Select ${escapeHtml(run.board?.name || run.id)} snapshot">
      </label>
      <div class="item-info">
        <span class="item-name" title="${escapeHtml(run.board?.name || run.id)}">${escapeHtml(run.board?.name || run.id)}</span>
        <details class="row-details">
          <summary>Details</summary>
          <div class="row-detail-body">
            <span class="item-meta">${escapeHtml(runTimestamp(run))}</span>
            <span class="item-meta">${escapeHtml(run.board?.id || "no board id")} · ${escapeHtml(run.id)}</span>
            <span class="item-meta">${escapeHtml(run.summary?.source_items || 0)} items · ${escapeHtml(run.summary?.source_connectors || 0)} connectors</span>
          </div>
        </details>
      </div>
      <div class="item-actions">
        ${generate ? actionButton(generate, "cpu", "Generate locally", true) : ""}
        <button class="btn-delicate" type="button" data-report-run="${escapeHtml(run.id)}" title="View report" aria-label="View report">${icon("file")}</button>
      </div>
    </div>
  `;
}

function renderPackageItem(run) {
  const upload = run.actions?.find((action) => action.id === "upload");
  const verify = run.actions?.find((action) => action.id === "verify_upload");
  const packageText = (run.artifacts?.packages || []).map((pkg) => byteLabel(pkg.bytes)).join(", ");
  const report = run.artifacts?.report || {};
  return `
    <div class="list-item ${report.fail_count ? "error" : ""}">
      <label class="select-box" title="Select package">
        <input type="checkbox" data-select-panel="packages" value="${escapeHtml(run.id)}" aria-label="Select ${escapeHtml(run.board?.name || run.id)} package">
      </label>
      <div class="item-info">
        <span class="item-name" title="${escapeHtml(run.board?.name || run.id)}.lucid">${escapeHtml(run.board?.name || run.id)}.lucid</span>
        <details class="row-details">
          <summary>Details</summary>
          <div class="row-detail-body">
            <span class="item-meta">${escapeHtml(runTimestamp(run))}</span>
            <span class="item-meta">${escapeHtml(packageText || "package present")} · ${statusBadge(report.status || "missing")}</span>
            <span class="item-meta">${escapeHtml(report.warn_count || 0)} warnings · ${escapeHtml(report.fail_count || 0)} failures · ${escapeHtml(report.approximated_count || 0)} approximations</span>
          </div>
        </details>
      </div>
      <div class="item-actions">
        ${upload ? actionButton(upload, "upload", "Upload to Lucid", true) : ""}
        <button class="btn-delicate" type="button" data-report-run="${escapeHtml(run.id)}" title="View report" aria-label="View report">${icon("file")}</button>
        ${verify ? actionButton(verify, "check", "Verify upload") : ""}
      </div>
    </div>
  `;
}

function renderLucidChartItem(run) {
  const verify = run.actions?.find((action) => action.id === "verify_upload");
  const uploads = run.artifacts?.uploads || [];
  const trash = uploads.length ? {
    id: "trash_previous",
    label: "Trash Lucid URL",
    method: "POST",
    href: `/api/runs/${run.id}/trash-previous`,
    enabled: true,
    remote_effect: "lucid_trash",
    requires_confirm: true,
    urls: uploads.map((item) => item.url),
  } : null;
  return `
    <div class="list-item">
      <label class="select-box" title="Select Lucid chart">
        <input type="checkbox" data-select-panel="lucid" value="${escapeHtml(run.id)}" aria-label="Select ${escapeHtml(run.board?.name || run.id)} Lucid chart">
      </label>
      <div class="item-info">
        <span class="item-name" title="${escapeHtml(run.board?.name || run.id)}">${escapeHtml(run.board?.name || run.id)}</span>
        <details class="row-details">
          <summary>Details</summary>
          <div class="row-detail-body">
            <span class="item-meta">${escapeHtml(run.status)} · ${escapeHtml(runTimestamp(run))}</span>
            <span class="item-meta">${escapeHtml(run.id)}</span>
            ${uploads.map((item) => `<span class="item-meta">${escapeHtml(item.document_id || "Lucid document")} · ${escapeHtml(item.verification_status || "not verified")}</span>`).join("")}
          </div>
        </details>
      </div>
      <div class="item-actions">
        ${uploads[0]?.url ? `<a class="btn-delicate primary-action" href="${escapeHtml(uploads[0].url)}" target="_blank" rel="noreferrer" title="Open Lucid chart" aria-label="Open Lucid chart">${icon("external")}</a>` : ""}
        ${verify ? actionButton(verify, "check", "Verify upload") : ""}
        ${trash ? actionButton(trash, "alert", "Trash Lucid URL") : ""}
      </div>
    </div>
  `;
}

function actionButton(action, iconName, title, primary = false) {
  const enabled = action.enabled !== false;
  return `<button class="btn-delicate ${primary ? "primary-action" : ""}" type="button" data-action='${escapeHtml(JSON.stringify(action))}' ${enabled ? "" : "disabled"} title="${escapeHtml(action.disabled_reason || title || action.label)}" aria-label="${escapeHtml(action.label)}">${icon(iconName)}</button>`;
}

function renderJobs() {
  const jobs = Array.from(app.jobs.values())
    .filter((job) => !app.hidden.jobs.has(job.id))
    .sort((a, b) => String(b.created_at || "").localeCompare(String(a.created_at || "")));
  const acquireJobs = jobs.filter((job) => job.type === "acquire_snapshot");
  const generateJobs = jobs.filter((job) => job.type === "generate_package");
  const uploadJobs = jobs.filter((job) => ["upload_lucid", "verify_upload", "trash_previous_upload"].includes(job.type));
  renderJobList("acquire-list", acquireJobs);
  renderJobList("generate-list", generateJobs);
  renderJobList("upload-job-list", uploadJobs);
  setDot("dot-job-acquire", jobGroupStatus(acquireJobs));
  setDot("dot-job-generate", jobGroupStatus(generateJobs));
  setDot("dot-job-upload", jobGroupStatus(uploadJobs));
  for (const job of jobs.slice(0, 3)) {
    if (ACTIVE_JOB_STATUSES.has(job.status)) {
      appendJobProgress(job);
    }
  }
}

function renderJobList(id, jobs) {
  const list = $(`#${id}`);
  if (!jobs.length) {
    list.innerHTML = `<div class="empty-state idle">Idle</div>`;
    return;
  }
  list.innerHTML = jobs.slice(0, 5).map((job) => `
    <div class="list-item ${["failed", "needs_auth"].includes(job.status) ? "error" : ""}">
      <div class="item-info">
        <span class="item-name" title="${escapeHtml(job.label || job.type)}">${escapeHtml(job.label || job.type)}</span>
        <details class="row-details">
          <summary>Details</summary>
          <div class="row-detail-body">
            <span class="item-meta">${escapeHtml(job.status)} · ${escapeHtml(formatDate(job.created_at))}</span>
            ${(job.progress || []).slice(-1).map((line) => `<span class="item-meta">${escapeHtml(line)}</span>`).join("")}
          </div>
        </details>
      </div>
      ${ACTIVE_JOB_STATUSES.has(job.status) ? icon("loader", "spin") : statusBadge(job.status)}
    </div>
  `).join("");
}

function jobGroupStatus(jobs) {
  if (jobs.some((job) => ACTIVE_JOB_STATUSES.has(job.status))) return "running";
  if (jobs.some((job) => ["failed", "needs_auth"].includes(job.status))) return "failed";
  if (jobs.some((job) => job.status === "complete")) return "complete";
  return "missing";
}

function appendJobProgress(job) {
  const latest = (job.progress || []).slice(-1)[0];
  if (latest) systemLog(`${job.label || job.type}: ${latest}`);
}

async function saveConfig() {
  const secrets = {};
  for (const formId of ["config-form", "lucid-form"]) {
    const form = new FormData($(`#${formId}`));
    for (const key of ["miro_client_id", "miro_client_secret", "lucid_client_id", "lucid_client_secret"]) {
      const value = String(form.get(key) || "").trim();
      if (value) secrets[key] = value;
    }
  }
  if (!Object.keys(secrets).length) {
    systemLog("No new credential values supplied; rechecking state.", "warn");
    await loadState({ silent: true });
    return;
  }
  try {
    const state = await api("/api/config", {
      method: "POST",
      body: JSON.stringify({ secrets }),
    });
    app.state = state;
    app.writeToken = state.server?.write_token || app.writeToken;
    $("#config-form").reset();
    $("#lucid-form").reset();
    renderAll();
    systemLog("Credentials saved and checks refreshed.", "success");
  } catch (error) {
    systemLog(`Config save failed: ${error.message}`, "error");
  }
}

async function startOAuth(provider) {
  const action = app.state?.connections?.[provider]?.actions?.[0] || {
    id: `connect_${provider}`,
    href: `/api/oauth/${provider}/start`,
    method: "POST",
    enabled: true,
  };
  if (action.enabled === false) {
    systemLog(action.disabled_reason || `${provider} credentials are missing.`, "error");
    openUnifiedModal(provider);
    return;
  }
  try {
    const payload = await api(action.href, {
      method: "POST",
      body: JSON.stringify(requestBodyForAction(action)),
    });
    app.lastOAuth[provider] = payload;
    renderOAuthResult(provider);
    openUnifiedModal(provider);
    window.open(payload.authorization_url, "_blank", "noopener,noreferrer");
    systemLog(`${provider} OAuth URL opened.`, "success");
    await loadState({ silent: true });
  } catch (error) {
    systemLog(`${provider} OAuth start failed: ${error.message}`, "error");
    openUnifiedModal(provider);
  }
}

async function submitManualCallback(event) {
  event.preventDefault();
  const form = new FormData(event.currentTarget);
  const provider = String(form.get("provider") || "miro");
  const callbackUrl = String(form.get("callback_url") || "").trim();
  if (!callbackUrl) {
    systemLog("Manual callback URL is required.", "error");
    return;
  }
  try {
    const state = await api(`/api/oauth/${provider}/callback`, {
      method: "POST",
      body: JSON.stringify({ callback_url: callbackUrl }),
    });
    app.state = state;
    app.lastOAuth[provider] = null;
    event.currentTarget.reset();
    renderAll();
    systemLog(`${provider} OAuth completed by manual callback.`, "success");
  } catch (error) {
    systemLog(`Manual callback failed: ${error.message}`, "error");
  }
}

async function loadBoards() {
  try {
    $("#load-boards").disabled = true;
    const payload = await api("/api/boards");
    app.hidden.boards.clear();
    app.boards = payload.boards || [];
    renderBoards();
    drawEdges();
    systemLog(`Loaded ${app.boards.length} board(s) from Miro.`, "success");
  } catch (error) {
    systemLog(`Board list failed: ${error.message}`, "error");
  } finally {
    $("#load-boards").disabled = false;
  }
}

async function acquireBoard(boardId, boardName = "") {
  if (!boardId) {
    systemLog("A Miro board ID is required.", "error");
    return;
  }
  try {
    const handle = await api("/api/runs/acquire", {
      method: "POST",
      body: JSON.stringify({ board_id: boardId, board_name: boardName || undefined, auto_generate: false }),
    });
    registerJobHandle(handle, "Acquiring Miro snapshot");
  } catch (error) {
    systemLog(`Acquire failed: ${error.message}`, "error");
  }
}

async function runAction(action, extra = {}) {
  if (action.requires_confirm) {
    const ok = window.confirm(`${action.label} will ${remoteEffectLabel(action.remote_effect)}. Continue?`);
    if (!ok) return;
  }
  try {
    const method = String(action.method || "POST").toUpperCase();
    const payload = await api(action.href, {
      method,
      body: method === "GET" ? undefined : JSON.stringify(requestBodyForAction(action, extra)),
    });
    if (payload.authorization_url) {
      const provider = payload.provider || (action.id.includes("lucid") ? "lucid" : "miro");
      app.lastOAuth[provider] = payload;
      renderOAuthResult(provider);
      window.open(payload.authorization_url, "_blank", "noopener,noreferrer");
    }
    if (payload.job_id) {
      registerJobHandle(payload, action.label);
    } else {
      systemLog(`${action.label} completed.`, "success");
      await loadState({ silent: true });
    }
  } catch (error) {
    systemLog(`${action.label} failed: ${error.message}`, "error");
  }
}

function registerJobHandle(handle, label) {
  const job = {
    id: handle.job_id,
    status: handle.status,
    label: label || handle.job_id,
    remote_effect: handle.remote_effect,
    links: { self: handle.state_url },
  };
  app.jobs.set(job.id, job);
  scheduleJobPoll(job.id);
  renderJobs();
  renderPipes();
  systemLog(`${label || "Job"} started: ${handle.job_id}`, "success");
  scheduleStatePoll();
}

function remoteEffectLabel(effect) {
  return {
    none: "run locally only",
    miro_read: "read from Miro",
    lucid_write: "write to Lucid",
    lucid_read: "read from Lucid",
    lucid_trash: "move Lucid documents to trash",
  }[effect || "none"] || "call a remote service";
}

async function loadReport(runId) {
  try {
    const payload = await api(`/api/runs/${encodeURIComponent(runId)}/report`, {
      headers: { Accept: "application/json" },
    });
    renderReport(payload);
    $("#report-modal").classList.add("open");
  } catch (error) {
    systemLog(`Report load failed: ${error.message}`, "error");
  }
}

function renderReport(payload) {
  const text = payload.text || "";
  const checks = text.split(/\r?\n/).filter((line) => /^\[(PASS|WARN|FAIL)\]/.test(line)).map((line) => {
    const match = line.match(/^\[(PASS|WARN|FAIL)\]\s*(.*)$/);
    return { status: (match?.[1] || "WARN").toLowerCase(), text: match?.[2] || line };
  });
  const approximations = text.split(/\r?\n/).filter((line) => /approximat/i.test(line)).slice(0, 8);
  $("#report-panel").innerHTML = `
    <h3 class="modal-title">${escapeHtml(payload.run_id)}</h3>
    <div class="item-meta">${escapeHtml(payload.path || "")}</div>
    <div class="report-checks">
      ${checks.length ? checks.map((check) => `<div class="report-line">${statusBadge(check.status)}<p>${escapeHtml(check.text)}</p></div>`).join("") : `<div class="empty-state">No structured checklist lines found.</div>`}
    </div>
    ${approximations.length ? `<h3>Approximations</h3><div class="report-checks">${approximations.map((line) => `<div class="report-line">${statusBadge("warning")}<p>${escapeHtml(line.replace(/^- /, ""))}</p></div>`).join("")}</div>` : ""}
    <pre class="raw-report">${escapeHtml(text)}</pre>
  `;
}

function drawEdges() {
  const svg = $("#svg-canvas");
  svg.innerHTML = "";
  for (const edge of logicalEdges) {
    const from = $(`#${edge.from}`);
    const to = $(`#${edge.to}`);
    if (!from || !to) continue;
    const startX = edge.vertical ? from.offsetLeft + from.offsetWidth / 2 : from.offsetLeft + from.offsetWidth;
    const startY = edge.vertical ? from.offsetTop + from.offsetHeight : from.offsetTop + from.offsetHeight / 2;
    const endX = edge.vertical ? to.offsetLeft + to.offsetWidth / 2 : to.offsetLeft;
    const endY = edge.vertical ? to.offsetTop : to.offsetTop + to.offsetHeight / 2;
    const d = edge.vertical
      ? `M ${startX} ${startY} C ${startX} ${startY + 70}, ${endX} ${endY - 70}, ${endX} ${endY}`
      : `M ${startX} ${startY} C ${startX + 80} ${startY}, ${endX - 80} ${endY}, ${endX} ${endY}`;
    const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
    path.setAttribute("d", d);
    path.setAttribute("class", "pipe");
    path.setAttribute("id", `edge-${edge.from}-${edge.to}`);
    svg.appendChild(path);
  }
  renderPipes();
}

function renderPipes() {
  const jobs = Array.from(app.jobs.values());
  for (const edge of logicalEdges) {
    const path = $(`#edge-${edge.from}-${edge.to}`);
    if (!path) continue;
    const relevant = jobs.filter((job) => edge.jobTypes.includes(job.type));
    path.classList.toggle("active", relevant.some((job) => ACTIVE_JOB_STATUSES.has(job.status)));
    path.classList.toggle("error", relevant.some((job) => ["failed", "needs_auth"].includes(job.status)));
  }
}

function setTransform() {
  $("#canvas-content").style.transform = `translate(${app.pointX}px, ${app.pointY}px) scale(${app.scale})`;
}

function autoFitCanvas() {
  const viewport = $("#viewport");
  const dagWidth = 3120;
  const dagHeight = 1220;
  const viewWidth = viewport.clientWidth;
  const viewHeight = viewport.clientHeight;
  app.scale = Math.min(viewWidth / dagWidth, viewHeight / dagHeight) * 0.95;
  app.scale = Math.min(Math.max(0.3, app.scale), 1.2);
  app.pointX = 20;
  app.pointY = (viewHeight - dagHeight * app.scale) / 2;
  setTransform();
}

function adjustZoom(amount) {
  app.scale = Math.min(Math.max(0.2, app.scale + amount), 1.5);
  setTransform();
}

function toggleTray(forceOpen = false) {
  const tray = $("#system-tray");
  if (forceOpen) tray.classList.add("open");
  else tray.classList.toggle("open");
}

function systemLog(message, type = "info") {
  const logs = $("#tray-logs");
  const time = new Date().toLocaleTimeString([], { hour12: false });
  const className = type === "error" ? "log-error" : type === "success" ? "log-success" : type === "warn" ? "log-warn" : "";
  logs.insertAdjacentHTML("afterbegin", `<div class="log-entry ${className}">[${time}] ${escapeHtml(message)}</div>`);
}

function openUnifiedModal(tabId = "welcome") {
  $("#unified-modal").classList.add("open");
  switchModalPane(tabId);
}

function closeUnifiedModal() {
  $("#unified-modal").classList.remove("open");
}

function switchModalPane(tabId) {
  const modal = $("#unified-modal");
  $$(".modal-tab[data-pane]", modal).forEach((tab) => tab.classList.toggle("active", tab.dataset.pane === tabId));
  $$(".modal-pane", modal).forEach((pane) => pane.classList.toggle("active", pane.id === `pane-${tabId}`));
}

function bindEvents() {
  $("#refresh-state").addEventListener("click", () => loadState());
  $("#save-config").addEventListener("click", saveConfig);
  $("#save-lucid-config").addEventListener("click", saveConfig);
  $("#connect-miro").addEventListener("click", () => startOAuth("miro"));
  $("#connect-lucid").addEventListener("click", () => startOAuth("lucid"));
  $("#load-boards").addEventListener("click", loadBoards);
  $("#open-welcome").addEventListener("click", () => openUnifiedModal("welcome"));
  $("#engine-pill").addEventListener("click", () => openUnifiedModal("system"));
  $("#modal-close").addEventListener("click", closeUnifiedModal);
  $("#report-close").addEventListener("click", () => $("#report-modal").classList.remove("open"));
  $("#tray-toggle").addEventListener("click", () => toggleTray());
  $("#zoom-in").addEventListener("click", () => adjustZoom(0.1));
  $("#zoom-fit").addEventListener("click", autoFitCanvas);
  $("#zoom-out").addEventListener("click", () => adjustZoom(-0.1));
  $("#manual-callback-form").addEventListener("submit", submitManualCallback);
  $("#manual-acquire-form").addEventListener("submit", (event) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    acquireBoard(String(form.get("board_id") || "").trim(), String(form.get("board_name") || "").trim());
  });

  document.addEventListener("click", (event) => {
    const modal = event.target.closest("[data-modal-tab]");
    if (modal) {
      openUnifiedModal(modal.dataset.modalTab);
      return;
    }
    const modalTab = event.target.closest(".modal-tab[data-pane]");
    if (modalTab) {
      switchModalPane(modalTab.dataset.pane);
      return;
    }
    const sort = event.target.closest("[data-sort-panel]");
    if (sort) {
      const panel = sort.dataset.sortPanel;
      app.sort[panel] = app.sort[panel] === "asc" ? "desc" : "asc";
      renderBoards();
      renderRuns();
      systemLog(`${panel} sorted ${app.sort[panel] === "asc" ? "oldest first" : "newest first"}.`);
      return;
    }
    const selectAll = event.target.closest("[data-select-all]");
    if (selectAll) {
      togglePanelSelection(selectAll.dataset.selectAll);
      return;
    }
    const remove = event.target.closest("[data-remove-selected]");
    if (remove) {
      removeSelected(remove.dataset.removeSelected);
      return;
    }
    const clear = event.target.closest("[data-clear-jobs]");
    if (clear) {
      clearJobGroup(clear.dataset.clearJobs);
      return;
    }
    const copy = event.target.closest("[data-copy-target]");
    if (copy) {
      const target = $(`#${copy.dataset.copyTarget}`);
      navigator.clipboard.writeText(target.textContent || "").then(
        () => systemLog("Callback URI copied.", "success"),
        () => systemLog("Clipboard copy failed.", "error"),
      );
      return;
    }
    const boardButton = event.target.closest("[data-board-id]");
    if (boardButton) {
      acquireBoard(boardButton.dataset.boardId, boardButton.dataset.boardName);
      return;
    }
    const reportButton = event.target.closest("[data-report-run]");
    if (reportButton) {
      loadReport(reportButton.dataset.reportRun);
      return;
    }
    const actionButton = event.target.closest("[data-action]");
    if (actionButton) {
      const action = JSON.parse(actionButton.dataset.action);
      runAction(action, action.urls ? { urls: action.urls } : {});
    }
  });

  const viewport = $("#viewport");
  viewport.addEventListener("mousedown", (event) => {
    if (event.target.closest(".node-panel") || event.target.closest(".tray-handle") || event.target.closest(".zoom-controls")) return;
    event.preventDefault();
    app.startX = event.clientX - app.pointX;
    app.startY = event.clientY - app.pointY;
    app.panning = true;
  });
  window.addEventListener("mouseup", () => {
    app.panning = false;
  });
  viewport.addEventListener("mousemove", (event) => {
    if (!app.panning) return;
    app.pointX = event.clientX - app.startX;
    app.pointY = event.clientY - app.startY;
    setTransform();
  });
  viewport.addEventListener("wheel", (event) => {
    if (event.target.closest(".node-body") || event.target.closest(".tray-content")) return;
    event.preventDefault();
    const xs = (event.clientX - app.pointX) / app.scale;
    const ys = (event.clientY - app.pointY) / app.scale;
    app.scale *= event.deltaY > 0 ? 0.95 : 1 / 0.95;
    app.scale = Math.min(Math.max(0.2, app.scale), 1.5);
    app.pointX = event.clientX - xs * app.scale;
    app.pointY = event.clientY - ys * app.scale;
    setTransform();
  }, { passive: false });
  window.addEventListener("resize", () => {
    drawEdges();
    autoFitCanvas();
  });
}

bindEvents();
drawEdges();
autoFitCanvas();
openUnifiedModal("welcome");
loadState({ silent: true });
