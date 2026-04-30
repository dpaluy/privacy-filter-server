"""Loopback HTTP sidecar that exposes openai/privacy-filter for TraceBook.

TraceBook's Ruby client posts to POST /redact with {"text": "..."} and expects
{"detected_spans": [{"start": int, "end": int, "label": str}, ...]}.

Bind to 127.0.0.1 only — TraceBook validates loopback endpoints to prevent
sending raw chat text to a third-party host.
"""

import os
from typing import List

import torch
from fastapi import FastAPI
from pydantic import BaseModel
from transformers import AutoModelForTokenClassification, AutoTokenizer, pipeline

MODEL_ID = os.getenv("PRIVACY_FILTER_MODEL", "openai/privacy-filter")
DEVICE_PREF = os.getenv("PRIVACY_FILTER_DEVICE", "auto")


def resolve_device(pref: str) -> str:
    if pref != "auto":
        return pref
    if torch.backends.mps.is_available():
        return "mps"
    if torch.cuda.is_available():
        return "cuda"
    return "cpu"


device = resolve_device(DEVICE_PREF)
print(f"[sidecar] loading {MODEL_ID} on {device} ...", flush=True)

tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)
model = AutoModelForTokenClassification.from_pretrained(MODEL_ID)
model.to(device)
model.eval()

ner = pipeline(
    "token-classification",
    model=model,
    tokenizer=tokenizer,
    aggregation_strategy="simple",
    device=torch.device(device),
)

print(f"[sidecar] ready on {device}", flush=True)

app = FastAPI(title="TraceBook privacy-filter sidecar")


class RedactRequest(BaseModel):
    text: str


class Span(BaseModel):
    start: int
    end: int
    label: str


class RedactResponse(BaseModel):
    detected_spans: List[Span]


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "model": MODEL_ID, "device": device}


@app.post("/redact", response_model=RedactResponse)
def redact(req: RedactRequest) -> RedactResponse:
    if not req.text:
        return RedactResponse(detected_spans=[])

    with torch.inference_mode():
        results = ner(req.text)

    spans: List[Span] = []
    for r in results:
        label = r.get("entity_group") or r.get("entity")
        start = r.get("start")
        end = r.get("end")
        if label is None or start is None or end is None:
            continue
        spans.append(Span(start=int(start), end=int(end), label=str(label)))

    return RedactResponse(detected_spans=spans)
