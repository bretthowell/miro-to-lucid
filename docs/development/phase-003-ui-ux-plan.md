# Phase 003 Plan: Browser UI And UX

Last updated: 2026-05-20

Phase status: BASELINE IMPLEMENTED AND QA GREEN as of 2026-05-19. Owner refinements 001 through 003 implemented and locally verified as of 2026-05-20. The Phase 003 static SPA consumes the Phase 002 API contract without backend changes and preserves the accepted DAG/canvas direction.

Phase 003 owns the designed browser experience for the local Miro-to-Lucid utility. It consumes the Phase 002 backend APIs and should not need to redesign the backend plumbing.

Implementation clarifications accepted before Phase 003 work begins:

- `[DECIDED]` Use the supplied `docs/development/design-inputs/phase-003-prototype.html` as the visual/interaction target, adapting it to the real Phase 002 API rather than preserving its mock state controls.
- `[DECIDED]` Use adaptive polling against `GET /api/state` and `GET /api/jobs/<job_id>` instead of adding Server-Sent Events in this pass.
- `[DECIDED]` Keep local archive deletion out of scope because Phase 002 has no local destructive run-delete endpoint. Lucid remote cleanup may use the existing `trash-previous` endpoint where appropriate.
- `[DECIDED]` Do not rely on CDN-hosted icons or scripts. The local UI should render offline.
- `[DECIDED]` Callback URLs must be read from `/api/state`; do not hardcode prototype callback ports.
- `[DECIDED]` The UI should show a clear local-engine-disconnected state if API requests fail.

Backend contract: [`web-console-api-contract.md`](web-console-api-contract.md)

Status legend:

- `[TODO]` Not implemented yet.
- `[DONE]` Implemented and verified by the Phase 003 worker.
- `[DECIDED]` Product or design constraint accepted.

## Fixed UX Decisions

- `[DECIDED]` The UI is a single-page local utility, not a public SaaS application.
- `[DECIDED]` The user is a non-technical employee on a Mac.
- `[DECIDED]` The page should feel friendly and confidence-building without becoming a marketing site.
- `[DECIDED]` The page should use Miro and Lucid logos or permitted internal logo assets, with provenance tracked by Phase 002.
- `[DECIDED]` The UI must always show `localhost` callback URLs, never `127.0.0.1`.
- `[DECIDED]` The UI consumes Phase 002 APIs exactly as documented; backend contract changes should be explicit and versioned.
- `[DECIDED]` Long-running work is shown through job polling, not by freezing the page.
- `[DECIDED]` The current DAG-based browser UI is close enough to the supplied prototype that owner refinement 001 should be targeted polish and workflow correction, not a full redesign.

## Owner Refinement 001: DAG Workflow Clarity

Improve the accepted DAG UI so the first-run state, workflow topology, row density, and next actions are unambiguous.

Key results:

- `[DONE]` Show the welcome/help modal on first page load so users see the starting guidance without hunting for the help button.
- `[DONE]` Fix the disconnected banner so it appears only after a real failed backend state request, clears after reconnection, and stays hidden while the first state request is still pending.
- `[DONE]` Make list-heavy panels vertically resizable while preserving the pannable DAG canvas.
- `[DONE]` Render Live Miro Boards, Source Snapshots, Generated Packages, and Live Lucid Charts as compact rows by default.
- `[DONE]` Put item details behind a disclosure control in each row.
- `[DONE]` Add panel-header sort controls for the four list panels, defaulting to `Newest first` with a visible `Oldest first` toggle state.
- `[DONE]` Make the clear next action the blue primary action and place it first in row actions: Acquire for Live Miro Boards, Generate for Source Snapshots, Upload for Generated Packages, and Open/Review for Live Lucid Charts.
- `[DONE]` Re-layout the graph onto a horizontal workflow: Live Miro Boards -> Acquire -> Source Snapshots -> Generate -> Generated Packages -> Upload -> Live Lucid Charts.
- `[DONE]` Move Source Config above Live Miro Boards and connect it as an input into Live Miro Boards.
- `[DONE]` Move Lucid Destination above Live Lucid Charts and connect it as an input into Live Lucid Charts.
- `[DONE]` Add an explicit Upload operation node between Generated Packages and Live Lucid Charts.
- `[DONE]` Add a rightmost Live Lucid Charts list node populated from recorded upload artifacts.
- `[DONE]` Preserve the Phase 002 API contract; only change backend behavior if the UI cannot satisfy the refinement through existing state/actions.

## Owner Refinement 002: Welcome, Status, And Row Density

Separate user-facing first-run help from low-level system status, fix the visible disconnected banner, and make list rows materially denser.

Key results:

- `[DONE]` Keep the initial welcome modal user-facing: plain workflow explanation, no API readiness checklist.
- `[DONE]` Move readiness checks and manual callback fallback into a fourth `System` tab.
- `[DONE]` Make the top-right localhost engine pill open the `System` tab.
- `[DONE]` Make the engine pill green only when readiness checks are green, yellow when setup is incomplete, red when disconnected, and pending while connecting.
- `[DONE]` Fix the disconnected banner hidden state so CSS does not override the `hidden` attribute.
- `[DONE]` Increase vertical spacing between config nodes and workflow list nodes so the source/destination config panels do not overlap their downstream panels.
- `[DONE]` Keep only a single compact item name visible in list rows; timestamps, IDs, counts, report status, and upload details live inside each row disclosure.
- `[DONE]` Add cache-busted static asset references so browser refreshes pick up the corrected JavaScript and CSS.

## Owner Refinement 003: Demo Polish

Fix final demo blockers while keeping changes low risk and avoiding new backend contracts.

Key results:

- `[DONE]` Add modal tab click handling for `Welcome`, `Miro Auth`, `Lucid Auth`, and `System`.
- `[DONE]` Center a larger Miro -> Lucid brand mark above the welcome modal title.
- `[DONE]` Replace workflow pills with explicit first-step CTA copy for Miro Developer App and Lucid Developer App setup.
- `[DONE]` Add CTA buttons in the welcome modal that open the Miro and Lucid instruction tabs.
- `[DONE]` Add `All` and `Remove` controls to list panels. Remove is intentionally view-local because Phase 002 does not expose a safe local run deletion endpoint.
- `[DONE]` Add `Clear` controls to processing/job panels. Clear is intentionally view-local and does not cancel backend work.
- `[DONE]` Preserve the existing API surface; no destructive local deletion was added.

## Owner Refinement 004: 1.0 Packaging, Governance, And Release Readiness

Capture the final Phase 003 distribution work so Phase 004 can remain a forward-looking roadmap rather than a record of completed 1.0 release hygiene.

Key results:

- `[DONE]` Add MIT licensing at project root and inside the Claude Skill distribution.
- `[DONE]` Add provider/use notices clarifying that no affiliation, sponsorship, license, endorsement, approval, or warranty by Miro, Lucid, or Lucidchart is implied.
- `[DONE]` Add a developer security disposition file with UTC frontmatter, version, reviewed source hash, risk posture, findings, residual risks, and mitigations.
- `[DONE]` Leave room for independent security audit appendices from Gemini, Claude, Codex, and other reviewers without treating those appendices as certifications or warranties.
- `[DONE]` Package the utility as a Claude Skill under `skills/miro-to-lucid`.
- `[DONE]` Include skill helper scripts for start, stop, and status checks.
- `[DONE]` Include source, tests, docs, and developer references in the skill distribution for offline inspection and agent-assisted review.
- `[DONE]` Add version files and documentation references for `1.0.0-2026-05-20T17:57:46Z`.
- `[DONE]` Add `make package-skill` and `scripts/build_skill_zip.py` for repeatable timestamped zip builds.
- `[DONE]` Ensure generated zip filenames replace `:` with `-` while retaining RFC3339 timestamps in package metadata.
- `[DONE]` Keep generated release zips out of git so GitHub Releases can own downloadable distribution artifacts.
- `[DONE]` Add a clean local `Release 1.0.0` git commit and rewrite the one-commit local history so private `.ai/agent-track` notes are not retained in reachable history.
- `[DONE]` Add GitHub contribution infrastructure: contributing guide, changelog, code of conduct, issue templates, pull request template, CI workflow, release workflow, and Dependabot configuration.
- `[DONE]` Document shallow-clone contribution workflow for `https://github.com/bretthowell/miro-to-lucid` so downstream users can submit pull requests.
- `[DONE]` Add contribution policy that security audit findings should be handled in good faith: mitigate, document residual risk, or explain non-applicability.
- `[DONE]` Add a skill-resident knowledge base for engineering backlog, fidelity gaps, and intentionally unsupported features so offline agents can discover known issues before re-investigating them.
- `[DONE]` Raise vulnerable dependency floors for `requests` and `python-dotenv` before publication.
- `[DONE]` Disable environment-derived `.netrc` and proxy behavior for project-created Miro HTTP sessions.
- `[DONE]` Constrain Miro paginated API URLs to the configured HTTPS API origin before attaching bearer tokens.
- `[DONE]` Constrain authenticated Miro binary fetches to trusted resource hosts, with untrusted image URLs preserved as uncached URL-only assets.
- `[DONE]` Add skill and contributor guidance that future security posture reviews must refresh dependency advisory checks rather than relying only on older bundled audit notes.
- `[DONE]` Add optional detached release-integrity signing over the generated `SHA256SUMS` manifest, while preserving installability of the unsigned `.zip` / `.skill` archives.
- `[DONE]` Commit the release-signing public key and stable fingerprint (`8d0046f1d1caa34c5d61a24ae3b8959ef098b8f4bc668b22a0d67a62ef95ac1c`) while keeping the encrypted private key outside the repository and CI.
- `[DONE]` Publish the source repository at `https://github.com/bretthowell/miro-to-lucid`.
- `[DONE]` Publish GitHub Release `v1.0.0` at `https://github.com/bretthowell/miro-to-lucid/releases/tag/v1.0.0`.
- `[DONE]` Attach signed `1.0.0-2026-05-20T20-55-00Z` release assets: canonical `.zip`, byte-identical `.skill`, `SHA256SUMS`, detached `.sig`, and `signing-public.pem`.

## Objective 1: Create A Clear Home Page

Give users immediate confidence about what the tool does and what will happen next.

Key results:

- `[DONE]` Show Miro and Lucid logos/brand identifiers.
- `[DONE]` Include a short user-facing description of the migration utility.
- `[DONE]` Show a visible workflow strip: `Keys -> Connect -> Choose Board -> Generate -> Review -> Upload`.
- `[DONE]` Explain that this runs locally on the user's Mac.
- `[DONE]` Explain that Lucid uploads happen only after explicit user action.
- `[DONE]` Show readiness status near the top of the page.

## Objective 2: Make Setup Clear And Self-Healing

The user should understand what is missing and how to fix it without editing source files.

Key results:

- `[DONE]` Show setup checklists from `GET /api/state`.
- `[DONE]` Provide editable fields for Miro client ID/client secret.
- `[DONE]` Provide editable fields for Lucid client ID/client secret.
- `[DONE]` Show exact redirect URI strings with copy buttons.
- `[DONE]` Include links to relevant Miro and Lucid setup docs.
- `[DONE]` Explain that changing the local port requires changing provider redirect URI settings.
- `[DONE]` Provide a “Save and recheck” action.
- `[DONE]` Provide “Connect Miro” and “Connect Lucid” actions only when required credentials are present.
- `[DONE]` If OAuth is already complete, show “Connected” and last-known token presence without exposing the token.
- `[DONE]` If OAuth fails, show a concise error and the manual callback paste option.

## Objective 3: Make The Workflow Graph Understandable

Expose the migration DAG in a user-friendly way.

Key results:

- `[DONE]` Show the artifact/job progression from remote Miro board to local snapshot to Lucid package to uploaded Lucid document.
- `[DONE]` Distinguish data/artifact nodes from operation/job nodes.
- `[DONE]` Show which nodes are complete, missing, warning, running, failed, or blocked.
- `[DONE]` Selecting a node reveals available actions from the API `actions` array.
- `[DONE]` Actions that make remote calls should be visually distinct from local-only actions.
- `[DONE]` Upload action should be clearly final and explicit.

## Objective 4: Make Runs And Restarts Obvious

Cached snapshots and generated artifacts should be first-class UI objects.

Key results:

- `[DONE]` Show Miro board picker after Miro is connected.
- `[DONE]` “Acquire snapshot” creates a persistent source run archive.
- `[DONE]` “Generate locally” creates generated Lucid artifacts and report output without calling Lucid.
- `[DONE]` “Upload to Lucid” is a distinct final action.
- `[DONE]` Run history includes board name, board ID, timestamp, source status, generated status, upload status, warning/fail count, and Lucid URL.
- `[DONE]` Each run row offers “View report”, “Regenerate locally”, “Upload”, “Verify upload”, and “Open Lucid” where applicable.
- `[DONE]` Runs with approximations show a warning badge rather than appearing fully clean.
- `[DONE]` Failed jobs retain enough output for diagnosis.

## Objective 5: Present Fidelity Reports In Plain English

Expose the existing ASCII report in a form users and developers can act on.

Key results:

- `[DONE]` Show a visual checklist derived from the saved report.
- `[DONE]` Preserve access to the raw report text.
- `[DONE]` Separate failures from warnings and approximations.
- `[DONE]` Explain approximations as compatibility limits where appropriate, not silent defects.
- `[DONE]` Surface whether the run used Miro, Lucid, both, or neither.
- `[DONE]` Show replay instructions for developers.

## Objective 6: Keep The UI Small But Polished

Deliver a focused interface, not a large web product.

Key results:

- `[DONE]` Use a single-page layout with restrained typography, compact cards, and clear status badges.
- `[DONE]` Avoid nested cards and decorative complexity.
- `[DONE]` Make primary actions obvious and disabled until prerequisites are met.
- `[DONE]` Ensure text fits at common Mac laptop widths.
- `[DONE]` Include keyboard-accessible buttons and visible focus states.
- `[DONE]` Use periodic polling rather than websockets unless polling becomes demonstrably inadequate.
- `[DONE]` Add browser UI tests at the API-contract level first; add end-to-end browser automation only if the UI becomes complex enough to justify it.

## Phase 003 Acceptance Gate

Phase 003 is acceptable when:

- `[DONE]` A fresh user can open `http://localhost:<port>/` and understand the workflow within the first screen.
- `[DONE]` The home page displays logos, utility description, workflow strip, setup checklist, and run history.
- `[DONE]` The user can save credentials through the UI.
- `[DONE]` The user can complete Miro and Lucid OAuth through the UI.
- `[DONE]` The user can list Miro boards.
- `[DONE]` The user can acquire a board snapshot.
- `[DONE]` The user can generate local artifacts from that snapshot.
- `[DONE]` The user can read the fidelity report in the browser.
- `[DONE]` The user can upload the generated artifact to Lucid by explicit action.
- `[DONE]` The user can see and open the resulting Lucid URL.
- `[DONE]` The UI remains usable after a browser refresh or server restart by rehydrating from `GET /api/state`.
