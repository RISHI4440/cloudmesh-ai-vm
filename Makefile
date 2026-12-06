######################################################################
# Cloudmesh AI Example Makefile
######################################################################

# Variables
# ---------------------------------------------------------------------------
# Use the virtual‑environment created by the repository's setup script.
# This ensures that all commands (including pytest) run against the same
# isolated Python interpreter and package set.
VENV_BIN      := /Users/grey/work/cloudmesh-ai-vm/.venv/bin
PYTHON        := $(VENV_BIN)/python
PIP           := $(PYTHON) -m pip
PYTEST        := $(VENV_BIN)/pytest
PACKAGE_NAME  := $(shell basename $(CURDIR))
COMMAND_NAME  := cmc
TWINE         := $(PYTHON) -m twine
VERSION_FILE  := VERSION
GIT           := git
PYENVVERSION  := $(shell pyenv version-name)

# Repository information for API calls (override if needed)
GITHUB_REPO   := cloudmesh-ai/cloudmesh-ai-vm
.PHONY: help install clean build test reinstall \
  doc view check tag release test-html test-cov setup-test uninstall-all tmp-setup doc view publish requirements
.PHONY: precommit ensure-precommit install-precommit-hook run-precommit

help:
	@echo
	@echo "Makefile for the Example Cloudmesh extension:"
	@echo
	@echo "  install       - Install in editable mode for local development"
	@echo "  reinstall     - Clean and reinstall locally"
	@echo "  clean         - Remove build artifacts, cache, and test debris"
	@echo "  build         - Build distributions (sdist and wheel)"
	@echo "  check         - Build and validate metadata/README"
	@echo "  test          - Run pytest suite with HTML report"
	@echo "  test-cov      - Run pytest with coverage report"
	@echo "  setup-test    - Install test deps"
	@echo "  tag           - Create a git tag based on current version and push"
	@echo "  release       - Full Production Cycle: upload + tag"
	@echo "  doc           - Build documentation using mkdocs"
	@echo "  view          - Preview documentation locally"
	@echo "  view          - Start documentation server"
	@echo "  precommit      - Install pre-commit (if missing) and run all hooks"
	@echo
		@echo "  publish       - Deploy documentation to GitHub Pages"
	@echo "  requirements   - Update requirements.txt from pyproject.toml"

# --- DEVELOPMENT & TESTING ---

install:
	$(PIP) install -e .

requirements:
	# Regenerate the pinned requirements file after updating pyproject.toml
	ENVX/bin/pip-compile --output-file=requirements.txt pyproject.toml
test:
	$(PYTEST) -v tests/
	for d in ../cloudmesh-ai-*; do echo "--- $$d ---"; git -C $$d status -s; done

test-html:
	$(PYTEST) -v --html=.report.html tests/
	open .report.html

test-cov:
	$(PYTEST) --cov=cloudmesh.ai.command.vm --cov-report=term-missing tests/
61 | 	$(PYTEST) --cov=cloudmesh.ai.command.vm --cov-report=term-missing tests/

setup-test:
	$(PIP) install pytest pytest-mock pytest-cov pytest-html

# --- BUILD AND VALIDATE ---

build: clean
	@echo "Building distributions..."
	$(PYTHON) -m build

check: build
	@echo "Validating distribution metadata..."
	$(TWINE) check dist/*

tmp-setup:
	cd /tmp && pyenv local $$(pyenv global)

tag:
	@VERSION=$$(cat $(VERSION_FILE)); \
	echo "Tagging version v$$VERSION..."; \
	$(GIT) tag -a v$$VERSION -m "Release v$$VERSION"; \
	$(GIT) push origin v$$VERSION

release: upload tag
	@echo "Production release and tagging complete."

# -------------------------------------------------------------------
# Pre-commit handling
# -------------------------------------------------------------------

# Ensure the `pre-commit` binary is available, installing it into the
# current Python environment if necessary.
ensure-precommit:
	@command -v pre-commit >/dev/null 2>&1 || $(PYTHON) -m pip install pre-commit

# Install the pre‑commit git hook for the repository.
install-precommit-hook: ensure-precommit
	@pre-commit install

# Run all pre‑commit hooks against the entire code base. Useful for CI or
# a manual sanity check before committing.
run-precommit: install-precommit-hook
	@pre-commit run --all-files

# Convenience target that ensures pre‑commit is installed, installs the hook,
# and then runs all checks.
precommit: run-precommit

# --- DOCUMENTATION ---

# Documentation dependencies (used by the doc target and view target)
# requirements-docs.txt contains mkdocs, mkdocs-material, mkdocstrings, etc.
# The cloudmesh-ai-theme is the custom theme used by the site.
DOC_DEPS = requirements-docs.txt ../cloudmesh-ai-theme

# Install documentation dependencies before building or serving docs.
docs-deps:
	@echo "🔧 Installing documentation dependencies"
	# Ensure that pip is available inside the .venv (some venv creations miss it)
	$(PYTHON) -m ensurepip --upgrade || true
	$(PIP) install --upgrade pip setuptools wheel
	$(PIP) install -r $(word 1,$(DOC_DEPS))
	$(PIP) install -e $(word 2,$(DOC_DEPS))

doc: docs-deps
	@echo "✅ Docs dependencies installed – building site"
	mkdocs build

view: docs-deps
	@echo "✅ Docs dependencies installed – starting live server"
	lsof -ti:8000 | xargs kill -9 || true
	mkdocs serve --livereload

# --- CLEANUP & REINSTALL ---

uninstall-all:
	@echo "Searching for installed cloudmesh-ai packages..."
	@$(PIP) freeze | grep "cloudmesh-ai" | cut -d'=' -f1 | xargs $(PIP) uninstall -y || echo "No cloudmesh-ai packages found."

clean:
	@echo "Cleaning artifacts and temporary test plugins..."
	rm -rf build/ dist/ *.egg-info .pytest_cache .coverage .report.html
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	rm -rf tmp/cloudmesh-ai-*

reinstall: uninstall-all clean
	@echo "Performing fresh install..."
	$(PIP) install -e .

publish:
	@echo "Deploying MkDocs site to GitHub Pages..."
	mkdocs gh-deploy --version $$(cat VERSION)

# ---------------------------------------------------------------------
# docs-github: Deploy documentation to GitHub Pages and trigger the
# documentation workflow (docs.yml) automatically.
# This target builds the docs, pushes the built site to the gh-pages branch
# (via mkdocs gh-deploy) and then fires the workflow using the GitHub API.
# It requires the environment variable GITHUB_TOKEN to be set to a personal
# access token (or a GitHub Actions token) with the "repo" scope.  If the
# token is not present the workflow trigger is skipped.
# ---------------------------------------------------------------------
docs-github: docs-deps
	@echo "Deploying documentation to GitHub Pages..."
	mkdocs gh-deploy --force
	@echo "Triggering documentation workflow via GitHub API..."
	@if [ -z "$(GITHUB_TOKEN)" ]; then \
	    echo "⚠️ GITHUB_TOKEN not set – skipping workflow dispatch."; \
	else \
	    curl -X POST \
	        -H "Accept: application/vnd.github+json" \
	        -H "Authorization: token $(GITHUB_TOKEN)" \
	        https://api.github.com/repos/$(GITHUB_REPO)/actions/workflows/docs.yml/dispatches \
	        -d '{"ref":"main"}'; \
	fi
