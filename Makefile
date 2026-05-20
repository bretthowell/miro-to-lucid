SHELL := /bin/zsh

PYTHON ?= python3
ENV_FILE ?= .env
OAUTH_FLAGS ?= --manual-oauth

MAKE_TEST_TEMP_DIR_FROM_ENV := $(shell awk -F= '/^MAKE_TEST_TEMP_DIR=/{sub(/^[^=]*=/,""); print; exit}' $(ENV_FILE) 2>/dev/null)
MAKE_TEST_TEMP_DIR ?= $(if $(MAKE_TEST_TEMP_DIR_FROM_ENV),$(MAKE_TEST_TEMP_DIR_FROM_ENV),/private/tmp/middleware-miro-lucid-make)
MIGRATION_RUNS_DIR_FROM_ENV := $(shell awk -F= '/^MIGRATION_RUNS_DIR=/{sub(/^[^=]*=/,""); print; exit}' $(ENV_FILE) 2>/dev/null)
MIGRATION_RUNS_DIR ?= $(if $(MIGRATION_RUNS_DIR_FROM_ENV),$(MIGRATION_RUNS_DIR_FROM_ENV),.migration-runs)
BOARD_ID_FROM_ENV := $(shell awk -F= '/^MIRO_BOARD_ID=/{sub(/^[^=]*=/,""); print; exit}' $(ENV_FILE) 2>/dev/null)
BOARD_ID ?= $(BOARD_ID_FROM_ENV)
BOARD_ID_ARG := $(if $(BOARD_ID),--board-id '$(BOARD_ID)',)
REPLAY_DIR ?=
REPLAY_ARG := $(if $(REPLAY_DIR),--miro-replay-dir '$(REPLAY_DIR)',)
TITLE_SUFFIX ?=
TITLE_SUFFIX_ARG := $(if $(TITLE_SUFFIX),--title-suffix '$(TITLE_SUFFIX)',)
FORCE_LUCID_OAUTH ?=
FORCE_LUCID_OAUTH_ARG := $(if $(FORCE_LUCID_OAUTH),--force-lucid-oauth,)
KEEP_PREVIOUS_UPLOAD ?=
KEEP_PREVIOUS_UPLOAD_ARG := $(if $(KEEP_PREVIOUS_UPLOAD),--keep-previous-upload,)
VERIFY_UPLOAD ?=
VERIFY_UPLOAD_ARG := $(if $(VERIFY_UPLOAD),--verify-upload,)
LIVE_BOARD_ARG := $(if $(REPLAY_DIR),,$(BOARD_ID_ARG))
PACKAGE_BASE_VERSION ?= 1.0.0
PACKAGE_DIST_DIR ?= dist
PACKAGE_SKILL_DIR ?= skills/miro-to-lucid
PACKAGE_TIMESTAMP ?=
PACKAGE_TIMESTAMP_ARG := $(if $(PACKAGE_TIMESTAMP),--timestamp "$(PACKAGE_TIMESTAMP)",)
SIGNING_PRIVATE_KEY ?=
SIGNING_PUBLIC_KEY ?= release/signing-public.pem
SIGNING_PUBLIC_KEY_ARG := $(if $(wildcard $(SIGNING_PUBLIC_KEY)),--public-key "$(SIGNING_PUBLIC_KEY)",)

.PHONY: help web e2e dry-run replay-latest package-skill package-skill-signed

help:
	@echo "Targets:"
	@echo "  make e2e      Run interactive live migration, logging stdout/stderr."
	@echo "  make web      Start the localhost-only Phase 002 web service."
	@echo "  make dry-run  Run interactive Miro extraction + local .lucid packaging only."
	@echo "  make replay-latest  Re-run from the latest persistent source snapshot; no Miro/Lucid calls."
	@echo "  make package-skill  Build timestamped .zip and .skill Claude Skill archives."
	@echo "  make package-skill-signed SIGNING_PRIVATE_KEY=/path/key.pem  Build and sign checksum manifest."
	@echo ""
	@echo "Temp base: $(MAKE_TEST_TEMP_DIR)"
	@echo "Run archive base: $(MIGRATION_RUNS_DIR)"
	@echo "OAuth flags: $(OAUTH_FLAGS)"
	@echo "Board id: $(if $(BOARD_ID),$(BOARD_ID),<prompt>)"
	@echo "Default OAuth mode prints pasteable links. Use OAUTH_FLAGS= to auto-open a browser."
	@echo "Override by adding MAKE_TEST_TEMP_DIR=/path/to/temp-base to .env"
	@echo "Avoid board prompts by adding MIRO_BOARD_ID=<board-id> to .env or passing BOARD_ID=<board-id>"
	@echo "Replay without Miro calls by passing REPLAY_DIR=/path/to/source-miro"
	@echo "Set a Lucid import title suffix with TITLE_SUFFIX=' timestamp label'"
	@echo "Force a fresh Lucid OAuth token with FORCE_LUCID_OAUTH=1"
	@echo "Keep the previous recorded Lucid upload with KEEP_PREVIOUS_UPLOAD=1"
	@echo "Run read-only post-upload verification with VERIFY_UPLOAD=1"

web:
	$(PYTHON) -m web.server --port 8765 --env-file "$(ENV_FILE)"

e2e:
	@mkdir -p "$(MAKE_TEST_TEMP_DIR)"
	@run_dir="$(MAKE_TEST_TEMP_DIR)/e2e"; \
	log_file="$$run_dir/e2e.log"; \
	mkdir -p "$$run_dir"; \
	printf "%s\n" "$$run_dir" > "$(MAKE_TEST_TEMP_DIR)/latest-e2e-dir.txt"; \
	printf "%s\n" "$$log_file" > "$(MAKE_TEST_TEMP_DIR)/latest-e2e-log.txt"; \
	echo "Temp dir: $$run_dir"; \
	echo "Log file: $$log_file"; \
	$(PYTHON) -u main.py $(LIVE_BOARD_ARG) $(REPLAY_ARG) --auto-chunk $(TITLE_SUFFIX_ARG) $(FORCE_LUCID_OAUTH_ARG) $(KEEP_PREVIOUS_UPLOAD_ARG) $(VERIFY_UPLOAD_ARG) $(OAUTH_FLAGS) 2>&1 | tee "$$log_file"

dry-run:
	@mkdir -p "$(MAKE_TEST_TEMP_DIR)"
	@run_dir="$(MAKE_TEST_TEMP_DIR)/dry-run"; \
	log_file="$$run_dir/dry-run.log"; \
	mkdir -p "$$run_dir"; \
	printf "%s\n" "$$run_dir" > "$(MAKE_TEST_TEMP_DIR)/latest-dry-run-dir.txt"; \
	printf "%s\n" "$$log_file" > "$(MAKE_TEST_TEMP_DIR)/latest-dry-run-log.txt"; \
	echo "Temp dir: $$run_dir"; \
	echo "Log file: $$log_file"; \
	$(PYTHON) -u main.py $(BOARD_ID_ARG) --dry-run-output "$$run_dir/dry-run-output" --auto-chunk $(OAUTH_FLAGS) 2>&1 | tee "$$log_file"

replay-latest:
	@mkdir -p "$(MAKE_TEST_TEMP_DIR)"
	@latest_file="$(MIGRATION_RUNS_DIR)/latest-run.txt"; \
	if [[ ! -f "$$latest_file" ]]; then echo "No latest run archive found at $$latest_file"; exit 1; fi; \
	latest_run="$$(cat "$$latest_file")"; \
	run_dir="$(MAKE_TEST_TEMP_DIR)/replay-latest"; \
	log_file="$$run_dir/replay-latest.log"; \
	mkdir -p "$$run_dir"; \
	printf "%s\n" "$$run_dir" > "$(MAKE_TEST_TEMP_DIR)/latest-replay-dir.txt"; \
	printf "%s\n" "$$log_file" > "$(MAKE_TEST_TEMP_DIR)/latest-replay-log.txt"; \
	echo "Temp dir: $$run_dir"; \
	echo "Log file: $$log_file"; \
	echo "Replay source: $$latest_run/source-miro"; \
	$(PYTHON) -u main.py --miro-replay-dir "$$latest_run/source-miro" --dry-run-output "$$run_dir/dry-run-output" --auto-chunk 2>&1 | tee "$$log_file"

package-skill:
	$(PYTHON) scripts/build_skill_zip.py --skill-dir "$(PACKAGE_SKILL_DIR)" --base-version "$(PACKAGE_BASE_VERSION)" --dist-dir "$(PACKAGE_DIST_DIR)" $(PACKAGE_TIMESTAMP_ARG)

package-skill-signed: package-skill
	@if [[ -z "$(SIGNING_PRIVATE_KEY)" ]]; then echo "Set SIGNING_PRIVATE_KEY=/path/to/encrypted-private-key.pem"; exit 1; fi
	$(PYTHON) scripts/sign_release_artifacts.py --checksums "$$(cat "$(PACKAGE_DIST_DIR)/latest-miro-to-lucid-checksums.txt")" --private-key "$(SIGNING_PRIVATE_KEY)" $(SIGNING_PUBLIC_KEY_ARG)
