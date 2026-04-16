# Contributing

Thanks for your interest in improving `vault-kv-client`.

## Before Opening a PR

- Read the public docs and existing tests first.
- Open or reference an issue for non-trivial behavior changes.
- Keep changes focused and easy to review.

## Development Workflow

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -U pip uv
uv pip install -e ".[dev]"
ruff check .
mypy src
pytest -q
mkdocs build
```

## Contribution Expectations

- Preserve backward compatibility unless a breaking change is explicitly proposed.
- Prefer small, well-documented abstractions over clever shortcuts.
- Add or update tests for every behavior change.
- Update docs and changelog entries in the same PR when user-facing behavior changes.

## Pull Requests

Please include:

- problem statement
- approach summary
- test evidence
- migration notes if compatibility is affected
