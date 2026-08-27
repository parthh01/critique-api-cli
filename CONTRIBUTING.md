# Contributing

## Development setup

Use Python 3.10 or newer:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
pytest
```

Keep changes focused, add tests for behavior changes, and run the package build
before opening a pull request:

```bash
python -m build
python -m twine check dist/*
```

Do not include Critique API keys, responses containing private data, or other
credentials in issues, fixtures, logs, or commits.
