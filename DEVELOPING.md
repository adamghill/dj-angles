# Developing

Install [`uv`](https://docs.astral.sh/uv/) and [`just`](https://just.systems/). `node` is needed for the JavaScript tests.

1. `just sync`
1. `just check`

See [AGENTS.md](AGENTS.md) for how the code works and the other commands.

# Publishing

Check out [django-lib-conventions](https://github.com/adamghill/django-lib-conventions) beside this repo.

1. Add notes under `## Unreleased` in `CHANGELOG.md`
1. `just matrix`
1. `just docs-build`
1. `just release X.Y.Z`
1. `git push origin main vX.Y.Z`, which starts the GitHub Action that publishes to PyPI and creates the GitHub release
