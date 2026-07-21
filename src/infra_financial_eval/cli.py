from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path

from .documents import load_cases, load_documents
from .evaluation import DatasetEvaluation, evaluate_dataset
from .prompts import load_prompt, render_messages
from .providers import OllamaProvider
from .reporting import write_comparison_report, write_evaluation_report
from .runner import run_prompt_dataset


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="infra-financial-eval",
        description="Render, run, and evaluate infrastructure financial extraction prompts.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    render = subparsers.add_parser("render", help="Render one prompt and numbered source document")
    render.add_argument("--prompt", required=True)
    render.add_argument("--cases", default="data/cases.json")
    render.add_argument("--documents", default="data/documents")
    render.add_argument("--document-id", required=True)

    run = subparsers.add_parser("run", help="Run a prompt version through local Ollama")
    run.add_argument("--prompt", required=True)
    run.add_argument("--cases", default="data/cases.json")
    run.add_argument("--documents", default="data/documents")
    run.add_argument("--output", required=True)
    run.add_argument("--model", default="qwen2.5:7b-instruct")
    run.add_argument("--base-url", default="http://127.0.0.1:11434")
    run.add_argument("--timeout", type=float, default=120.0)

    evaluate = subparsers.add_parser(
        "evaluate", help="Score saved predictions against source and gold data"
    )
    evaluate.add_argument("--prompt-version", required=True)
    evaluate.add_argument("--predictions", required=True)
    evaluate.add_argument("--cases", default="data/cases.json")
    evaluate.add_argument("--documents", default="data/documents")
    evaluate.add_argument("--gold", default="data/gold")
    evaluate.add_argument("--report-json", required=True)
    evaluate.add_argument("--report-md", required=True)

    compare = subparsers.add_parser("compare", help="Compare two evaluation reports")
    compare.add_argument("--baseline", required=True)
    compare.add_argument("--candidate", required=True)
    compare.add_argument("--output", required=True)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.command == "render":
        prompt = load_prompt(args.prompt)
        cases = {case.document_id: case for case in load_cases(args.cases)}
        documents = load_documents(args.documents)
        case = cases.get(args.document_id)
        document = documents.get(args.document_id)
        if case is None or document is None:
            raise SystemExit(f"unknown document ID: {args.document_id}")
        print(json.dumps(render_messages(prompt, case, document), indent=2))
        return 0

    if args.command == "run":
        manifest = run_prompt_dataset(
            provider=OllamaProvider(
                model=args.model,
                base_url=args.base_url,
                timeout_seconds=args.timeout,
            ),
            prompt_path=args.prompt,
            cases_path=args.cases,
            documents_directory=args.documents,
            output_directory=args.output,
        )
        print(json.dumps(manifest, indent=2))
        return 0 if manifest["failed_cases"] == 0 else 1

    if args.command == "evaluate":
        evaluation = evaluate_dataset(
            prompt_version=args.prompt_version,
            cases=load_cases(args.cases),
            documents=load_documents(args.documents),
            gold_directory=args.gold,
            predictions_directory=args.predictions,
        )
        write_evaluation_report(
            evaluation,
            json_path=args.report_json,
            markdown_path=args.report_md,
        )
        print(evaluation.model_dump_json(indent=2))
        return 0 if evaluation.quality_gate == "pass" else 1

    baseline = DatasetEvaluation.model_validate_json(
        Path(args.baseline).read_text(encoding="utf-8")
    )
    candidate = DatasetEvaluation.model_validate_json(
        Path(args.candidate).read_text(encoding="utf-8")
    )
    write_comparison_report(baseline, candidate, args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
