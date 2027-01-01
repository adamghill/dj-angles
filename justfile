import? '../django-lib-conventions/release.justfile'

src := "src/dj_angles"
python_paths := "src tests benchmarks conftest.py noxfile.py"

# List commands
_default:
    just --list --unsorted --justfile {{ justfile() }}

# Set up .venv with the dev group (the latest Django) and install the git hooks
sync:
    uv sync
    uvx prek install

# Python tests (in-memory SQLite)
test *ARGS:
    .venv/bin/python -m pytest {{ ARGS }}

# The lines and branches the tests miss: test them, delete them, or leave them on purpose
coverage *ARGS:
    .venv/bin/python -m pytest --cov=dj_angles {{ ARGS }}

# JavaScript tests (needs node, and has no dependencies)
test-js:
    node --test tests/js/*.test.mjs

# The CI matrix (python x django) locally, via nox + uv. e.g. `just matrix -s tests-3.13`
matrix *ARGS="-s tests":
    uvx nox {{ ARGS }}

# Benchmarks, with compiled bytecode
bench *ARGS:
    env -u PYTHONDONTWRITEBYTECODE .venv/bin/python -m pytest benchmarks --benchmark-only --typeguard-packages= {{ ARGS }}

# Lint Python
lint:
    .venv/bin/ruff check {{ python_paths }}
    .venv/bin/ruff format --check {{ python_paths }}

# Format Python
fmt:
    .venv/bin/ruff format {{ python_paths }}
    .venv/bin/ruff check --fix {{ python_paths }}

# Functions with a cyclomatic complexity over MAX: a reason to look, not to split. Never fails
complexity MAX="10":
    .venv/bin/ruff check --select C901 --config "lint.mccabe.max-complexity={{ MAX }}" --output-format concise --exit-zero src

# Type-check the package code with ty (tests are left out: Django's dynamic attributes)
type *ARGS="src":
    .venv/bin/ty check {{ ARGS }}

# Lint, type-check and test: run before you commit
check: lint type test test-js

# Build the sdist and wheel into dist/
build:
    rm -rf dist && uv build

# Run the example project, with its database and example books
serve:
    uv run --package example python example/manage.py migrate
    uv run --package example python example/manage.py loaddata books
    uv run --package example python example/manage.py runserver 0:8789

# Build the documentation site in the same way as Read the Docs
docs-build:
    uv run --isolated --no-default-groups --group docs sphinx-build -T -W -b dirhtml docs/source docs/build
