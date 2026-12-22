# Contributing

## Development setup

Use Python 3.11–3.13 and install the development requirements:

```bash
python -m venv .venv
python -m pip install -r requirements-dev.txt
```

## Local checks

Before opening a pull request, run:

```bash
ruff check .
ruff format --check .
python -m compileall -q src main.py
pytest
python -m build --wheel
```

## Change guidelines

- Keep the risk engine deterministic and explain each scoring contribution.
- Do not describe the current score as a crash probability or validated prediction.
- Add tests for changed scoring, input constraints, and API behavior.
- Do not commit `.env` files, credentials, private incident records, or identifying road-user data.
- Keep batches bounded and avoid persisting submitted data without an approved data-governance design.
- Use Conventional Commit messages and update `CHANGELOG.md` for user-visible changes.
