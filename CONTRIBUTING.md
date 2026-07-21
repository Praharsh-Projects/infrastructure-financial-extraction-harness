# Contributing

Keep changes evidence-first and reproducible.

1. Add or change a source only with a matching analytical case and manually specified gold record.
2. Never overwrite an evaluated prompt version; create the next version instead.
3. Run `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy src`, and
   `uv run pytest --cov` before opening a change.
4. Do not commit real client material, personal data, credentials, or proprietary financial
   statements.
5. Describe any model run with its prompt hash, dataset hash, model identity, settings, and known
   failures. Do not generalize synthetic-set results to production accuracy.
