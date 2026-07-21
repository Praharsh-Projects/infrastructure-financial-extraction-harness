from __future__ import annotations

import hashlib
import json
import time
from datetime import UTC, datetime
from pathlib import Path

from .documents import load_cases, load_documents
from .parsing import OutputContractError, parse_extraction
from .prompts import OUTPUT_CONTRACT, load_prompt, render_messages
from .providers import ModelProvider, ProviderError


def _sha256_files(paths: list[Path]) -> str:
    digest = hashlib.sha256()
    for path in sorted(paths):
        digest.update(path.name.encode("utf-8"))
        digest.update(path.read_bytes())
    return digest.hexdigest()


def _prompt_sha256(prompt_path: Path) -> str:
    digest = hashlib.sha256()
    digest.update(b"prompt-definition\0")
    digest.update(prompt_path.read_bytes())
    digest.update(b"output-contract\0")
    digest.update(OUTPUT_CONTRACT.encode("utf-8"))
    return digest.hexdigest()


def run_prompt_dataset(
    *,
    provider: ModelProvider,
    prompt_path: str | Path,
    cases_path: str | Path,
    documents_directory: str | Path,
    output_directory: str | Path,
) -> dict[str, object]:
    prompt_file = Path(prompt_path)
    case_file = Path(cases_path)
    documents_root = Path(documents_directory)
    output_root = Path(output_directory)
    raw_root = output_root / "raw"
    output_root.mkdir(parents=True, exist_ok=True)
    raw_root.mkdir(parents=True, exist_ok=True)

    prompt = load_prompt(prompt_file)
    cases = load_cases(case_file)
    documents = load_documents(documents_root)
    successful = 0
    failures: list[dict[str, str]] = []
    started = time.perf_counter()

    for case in cases:
        document = documents.get(case.document_id)
        if document is None:
            failures.append({"document_id": case.document_id, "error": "document is missing"})
            continue
        try:
            raw = provider.generate(render_messages(prompt, case, document))
            (raw_root / f"{case.document_id}.txt").write_text(raw.strip() + "\n", encoding="utf-8")
            result = parse_extraction(
                raw,
                expected_document_id=case.document_id,
                expected_prompt_version=prompt.version,
            )
            (output_root / f"{case.document_id}.json").write_text(
                result.model_dump_json(indent=2) + "\n",
                encoding="utf-8",
            )
            successful += 1
        except (ProviderError, OutputContractError, OSError) as exc:
            failures.append({"document_id": case.document_id, "error": str(exc)})

    elapsed = time.perf_counter() - started
    manifest: dict[str, object] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "provider": type(provider).__name__,
        "model": provider.model_name,
        "prompt_version": prompt.version,
        "prompt_sha256": _prompt_sha256(prompt_file),
        "dataset_sha256": _sha256_files([case_file, *documents_root.glob("*.txt")]),
        "case_count": len(cases),
        "successful_cases": successful,
        "failed_cases": len(failures),
        "elapsed_seconds": round(elapsed, 3),
        "failures": failures,
    }
    (output_root / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n",
        encoding="utf-8",
    )
    return manifest
