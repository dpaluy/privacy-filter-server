# TraceBook Privacy Filter Sidecar

Loopback HTTP service that runs the [`openai/privacy-filter`](https://huggingface.co/openai/privacy-filter)
token-classification model and exposes the JSON contract [TraceBook's](https://github.com/dpaluy/tracebook/)
`Tracebook::Redaction::OpenAiPrivacyFilter` client expects.

The sidecar binds to `127.0.0.1` only. TraceBook's client validates loopback
endpoints — it will refuse to send raw chat text to a hosted Hugging Face API.

## Requirements

- [uv](https://docs.astral.sh/uv/) (`brew install uv`)
- ~5–8 GB free disk (PyTorch wheels + model weights)
- 16 GB RAM recommended (model is 1.5B params, fp32)

## Setup

```bash
uv sync
```

`uv` will fetch Python 3.12 and the deps pinned in `pyproject.toml`.

## Run

```bash
./run.sh
```

The first start downloads `openai/privacy-filter` from Hugging Face (cached
under `~/.cache/huggingface/`). Subsequent starts load from cache.

Defaults: `127.0.0.1:8765`. Override with env:

```bash
HOST=127.0.0.1 PORT=9000 ./run.sh
PRIVACY_FILTER_DEVICE=cpu ./run.sh   # force CPU; default auto-picks mps/cuda/cpu
PRIVACY_FILTER_MODEL=openai/privacy-filter ./run.sh
```

## Endpoints

### `POST /redact`

```bash
curl -s -X POST http://127.0.0.1:8765/redact \
  -H 'Content-Type: application/json' \
  -d '{"text":"Alice emailed alice@example.com from 120 Congress Ave."}'
```

```json
{
  "detected_spans": [
    { "start": 0,  "end": 5,  "label": "private_person" },
    { "start": 14, "end": 31, "label": "private_email" },
    { "start": 37, "end": 53, "label": "private_address" }
  ]
}
```

Labels (eight): `account_number`, `private_address`, `private_email`,
`private_person`, `private_phone`, `private_url`, `private_date`, `secret`.

### `GET /health`

```json
{ "status": "ok", "model": "openai/privacy-filter", "device": "mps" }
```

## Wiring TraceBook to the sidecar

In a host app (e.g. `tex-support`):

```bash
TRACEBOOK_OPENAI_PRIVACY_FILTER_ENABLED=true \
TRACEBOOK_OPENAI_PRIVACY_FILTER_ENDPOINT=http://127.0.0.1:8765 \
TRACEBOOK_OPENAI_PRIVACY_FILTER_TIMEOUT=10 \
TRACEBOOK_OPENAI_PRIVACY_FILTER_FAILURE_MODE=raise \
mise exec -- bin/rails server
```

The TraceBook client appends `/redact` automatically when the endpoint path is
empty or `/`.

### Timeout

TraceBook defaults to **0.5s**. CPU and even MPS inference on a 1.5B-parameter
model will routinely exceed that on a single request. Set
`TRACEBOOK_OPENAI_PRIVACY_FILTER_TIMEOUT=10` (or higher) while testing.

### Failure mode

- `fallback` (default): on any sidecar/timeout error, fall back to regex-only
  redaction. Quiet — good for production.
- `raise`: bubble errors up. Use this while testing so timeouts and bad
  responses are visible.

## Performance notes

- **Apple Silicon (MPS)**: ~50–300 ms per short message after warmup.
- **CPU**: ~1–3 s per message. Bump the TraceBook timeout accordingly.
- The first request after boot is slower — the model is lazily compiled.

## Troubleshooting

**`ConfigurationError: ... must be localhost or a loopback IP address`** — the
endpoint host is not loopback. Use `127.0.0.1`, `::1`, or `localhost`.

**`Net::ReadTimeout`** in Rails logs — bump
`TRACEBOOK_OPENAI_PRIVACY_FILTER_TIMEOUT`. Default 0.5s is too tight for this
model on CPU/MPS.

**`MPS backend out of memory`** — set `PRIVACY_FILTER_DEVICE=cpu` or close
other GPU-using apps.

**Model download stalls** — Hugging Face occasionally rate-limits anonymous
downloads. Authenticate with `huggingface-cli login` and retry.

## Layout

```
.
├── .python-version    # uv pins Python to 3.12
├── pyproject.toml     # uv-managed deps (fastapi, transformers, torch, ...)
├── sidecar.py         # FastAPI app: POST /redact, GET /health
└── run.sh             # ./run.sh → uv run uvicorn sidecar:app
```
