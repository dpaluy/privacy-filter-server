# Repository Guidelines

## Project Structure & Module Organization

This repository is a small Python sidecar for TraceBook privacy redaction.
`sidecar.py` contains the FastAPI app, model loading, `/health`, and `/redact`
endpoints. `run.sh` starts uvicorn with loopback defaults. `pyproject.toml`
and `uv.lock` define the uv-managed Python environment. `README.md` documents
the TraceBook contract, host-app environment variables, and troubleshooting.
There is no separate assets directory or test suite at the moment; add tests
under `tests/` if behavior grows beyond simple endpoint smoke coverage.

## Build, Test, and Development Commands

- `uv sync` installs Python and the locked dependencies.
- `./run.sh` starts the sidecar on `127.0.0.1:8765`.
- `HOST=127.0.0.1 PORT=9000 ./run.sh` starts on a non-default local port.
- `PRIVACY_FILTER_DEVICE=cpu ./run.sh` forces CPU inference when MPS/CUDA is
  unavailable or unstable.
- `curl -s http://127.0.0.1:8765/health` checks that the model loaded.
- `uv run python -m py_compile sidecar.py` is the current lightweight syntax
  check when no dedicated tests are present.

## Coding Style & Naming Conventions

Use Python 3.11-3.12 compatible code. Keep the sidecar single-purpose and
explicit: small request/response Pydantic models, clear endpoint functions, and
module constants for environment-controlled settings. Follow the existing
4-space Python indentation, snake_case functions and variables, and UPPER_CASE
constants. Avoid new dependencies unless they materially simplify model
serving, endpoint validation, or test coverage.

## Testing Guidelines

There is no committed pytest suite yet. For endpoint changes, run the service
locally and verify both `/health` and `/redact` with representative private
text. If adding tests, prefer `tests/test_*.py`, keep model-heavy tests opt-in
or mocked, and cover the JSON contract:
`{"detected_spans":[{"start":int,"end":int,"label":str}]}`.

## Commit & Pull Request Guidelines

The current history only contains an `initial` commit, so conventions are still
light. Use concise, imperative commit subjects that explain intent, for example
`Tighten loopback sidecar validation`. PRs should describe the behavior change,
list verification commands, note model/device implications, and include sample
request/response output when endpoint behavior changes. Link related TraceBook
or host-app issues when applicable.

## Security & Configuration Tips

Keep the service bound to loopback addresses only. Do not send raw chat text to
hosted endpoints. Preserve TraceBook compatibility for
`TRACEBOOK_OPENAI_PRIVACY_FILTER_ENDPOINT`, timeout, and failure-mode settings.
