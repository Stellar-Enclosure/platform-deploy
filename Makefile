.DEFAULT_GOAL := help
SHELL := /bin/sh
ROOT := $(abspath $(dir $(lastword $(MAKEFILE_LIST))))
PYTHON ?= $(shell command -v python3.15 || command -v python3.14 || command -v python3.13 || command -v python3.12 || command -v python3.11 || command -v /opt/homebrew/bin/python3 || command -v python3)
UV ?= $(shell command -v uv || command -v /opt/homebrew/bin/uv || printf uv)
UV_CACHE_DIR ?= /tmp/stellar-phase0-uv-cache
NODE ?= $(shell command -v node || command -v /opt/homebrew/bin/node || printf node)
KUBECTL ?= $(shell command -v kubectl || command -v /opt/homebrew/bin/kubectl || printf kubectl)

KUSTOMIZE_PATHS := . \
	overlays/pve-test/argocd \
	overlays/pve-test/foundation \
	overlays/pve-test/apps/portal \
	overlays/pve-test/apps/tianquan \
	overlays/pve-test/apps/tianshu \
	overlays/pve-test/apps/yuheng \
	overlays/pve-test/apps/yaoguang \
	overlays/pve-test/apps/tianji \
	overlays/pve-test/apps/tianxuan \
	overlays/pve-test/apps/kaiyang \
	overlays/pve-test/apps/chuanshe \
	overlays/pve-test/apps/tianshi \
	overlays/pve-prod/argocd \
	overlays/pve-prod/foundation \
	overlays/pve-prod/apps/portal \
	overlays/pve-prod/apps/tianquan \
	overlays/pve-prod/apps/tianshu \
	overlays/pve-prod/apps/yuheng \
	overlays/pve-prod/apps/yaoguang \
	overlays/pve-prod/apps/tianji \
	overlays/pve-prod/apps/tianxuan \
	overlays/pve-prod/apps/chuanshe \
	overlays/pve-prod/apps/tianshi

.PHONY: help check check-kustomize lint test check-links

help: ## [OFFLINE] Show platform-deploy offline verification targets
	@awk 'BEGIN {FS = ":.*## "} /^[a-zA-Z_-]+:.*## / {printf "%-22s %s\n", $$1, $$2}' "$(ROOT)/Makefile"

check: check-kustomize lint test check-links ## [OFFLINE] Run all offline checks (kustomize, lint, unit tests, links)

check-kustomize: ## [OFFLINE] Render root and all pve-test Argo CD overlay paths
	@cd "$(ROOT)" && \
	for p in $(KUSTOMIZE_PATHS); do \
		"$(KUBECTL)" kustomize "$$p" >/dev/null || exit 1; \
		printf 'kustomize OK: %s\n' "$$p"; \
	done

lint: ## [OFFLINE] Syntax-check Python and Node.js tools under tools/
	@cd "$(ROOT)" && \
	PYTHONDONTWRITEBYTECODE=1 "$(PYTHON)" -B -c 'import pathlib, py_compile; files = sorted(pathlib.Path("tools").rglob("*.py")); [py_compile.compile(str(f), doraise=True) for f in files]; print(f"Python syntax OK: {len(files)} files")' && \
	for f in tools/*.mjs; do \
		[ -f "$$f" ] || continue; \
		"$(NODE)" --check "$$f" || exit 1; \
	done && \
	printf 'Node.js syntax OK\n'

test: ## [OFFLINE] Run unit tests under tools/tests/ (PyYAML + jsonschema)
	@cd "$(ROOT)" && \
	if PYTHONDONTWRITEBYTECODE=1 "$(PYTHON)" -B -c 'import yaml, jsonschema' >/dev/null 2>&1; then \
		PYTHONDONTWRITEBYTECODE=1 "$(PYTHON)" -B -m unittest discover -s tools/tests -p 'test_*.py' -v; \
	elif command -v "$(UV)" >/dev/null 2>&1 && [ -d "$(UV_CACHE_DIR)" ]; then \
		UV_CACHE_DIR="$(UV_CACHE_DIR)" PYTHONDONTWRITEBYTECODE=1 "$(UV)" run --no-project --offline --no-python-downloads --with pyyaml==6.0.4 --with jsonschema==4.26.0 python -B -m unittest discover -s tools/tests -p 'test_*.py' -v; \
	else \
		printf '%s\n' 'Use PYTHON with PyYAML + jsonschema installed, or set UV_CACHE_DIR to a populated offline uv cache.' >&2; exit 1; \
	fi

check-links: ## [OFFLINE] Verify relative Markdown links across top-level and reorganized docs
	@cd "$(ROOT)" && PYTHONDONTWRITEBYTECODE=1 "$(PYTHON)" -B tools/check_links.py \
		README.md \
		overlays/pve-test/README.md \
		overlays/pve-prod/README.md \
		tools/README.md \
		docs/README.md \
		docs/runbooks \
		docs/specs \
		docs/history/platform-deploy-step1 \
		candidates/README.md \
		promotions/README.md
