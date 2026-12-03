"""Compare two prompt revisions without writing prompts or model replies to the evidence report."""

import argparse
import hashlib
import json
import os
import re
from http.client import HTTPConnection, HTTPException
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


MAX_CASES = 50
MAX_PROMPT_BYTES = 16_000
MAX_OUTPUT_TOKENS = 512
RESPONSES_URL = "https://api.openai.com/v1/responses"
ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
PROVIDER_KEYS = {"openai": "OPENAI_API_KEY", "anthropic": "ANTHROPIC_API_KEY"}


class EvaluationError(Exception):
    """An incomplete comparison whose message is safe for a GitHub check."""


def load_text(path, max_bytes, label):
    try:
        with path.open("rb") as stream:
            raw = stream.read(max_bytes + 1)
        if len(raw) > max_bytes:
            raise EvaluationError(f"{label} is too large.")
        value = raw.decode("utf-8")
    except (OSError, UnicodeError) as error:
        raise EvaluationError(f"Could not read {label} as UTF-8.") from error
    if not value.strip():
        raise EvaluationError(f"{label} is empty.")
    return value


def parse_json(value, label):
    try:
        return json.loads(value)
    except ValueError as error:
        raise EvaluationError(f"{label} is not valid JSON.") from error


def normalize(text):
    return " ".join(text.casefold().split())


def load_cases(text):
    suite = parse_json(text, "Test suite")
    cases = suite.get("cases") if isinstance(suite, dict) else None
    if not isinstance(cases, list) or not 1 <= len(cases) <= MAX_CASES:
        raise EvaluationError(f"Test suite must contain 1 to {MAX_CASES} cases.")
    seen = set()
    for case in cases:
        case_id = case.get("id") if isinstance(case, dict) else None
        if not isinstance(case_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", case_id) or case_id in seen:
            raise EvaluationError("Case IDs must be distinct and contain only letters, numbers, underscores, or dashes.")
        seen.add(case_id)
        question = case.get("input")
        if not isinstance(question, str) or not question.strip() or len(question.encode("utf-8")) > 4000:
            raise EvaluationError(f"Case {case_id} needs an input of at most 4,000 bytes.")
        for rule in ("must_contain", "must_not_contain"):
            values = case.get(rule, [])
            if not isinstance(values, list) or len(values) > 20 or any(
                not isinstance(value, str) or not value.strip() for value in values
            ):
                raise EvaluationError(f"Case {case_id} has an invalid {rule} list.")
        if not (case.get("must_contain") or case.get("must_not_contain")):
            raise EvaluationError(f"Case {case_id} must have at least one assertion.")
    return cases


def score(reply, case):
    answer = normalize(reply)
    failures = [
        f"missing_required_text_{index}" for index, value in enumerate(case.get("must_contain", []), 1)
        if normalize(value) not in answer
    ]
    failures.extend(
        f"contains_disallowed_text_{index}" for index, value in enumerate(case.get("must_not_contain", []), 1)
        if normalize(value) in answer
    )
    return failures


def post_json(url, body, headers):
    request = Request(url, data=json.dumps(body).encode("utf-8"),
                      headers={"Content-Type": "application/json", **headers}, method="POST")
    try:
        with urlopen(request, timeout=60) as response:
            payload = json.load(response)
    except HTTPError as error:
        raise EvaluationError(f"Model provider returned HTTP {error.code}.") from error
    except (URLError, TimeoutError, ValueError) as error:
        raise EvaluationError("Model provider did not return a readable response.") from error
    return payload


def request_response(model, prompt, question, api_key):
    payload = post_json(RESPONSES_URL, {
        "model": model, "instructions": prompt, "input": question,
        "max_output_tokens": MAX_OUTPUT_TOKENS, "store": False,
    }, {"Authorization": f"Bearer {api_key}"})
    if not isinstance(payload, dict) or payload.get("status") != "completed":
        raise EvaluationError("Model response did not complete.")
    outputs = payload.get("output")
    if not isinstance(outputs, list):
        raise EvaluationError("Model response did not contain evaluable text.")
    text = " ".join(
        block["text"] for item in outputs
        if isinstance(item, dict) and item.get("type") == "message" and isinstance(item.get("content"), list)
        for block in item["content"]
        if isinstance(block, dict) and block.get("type") == "output_text" and isinstance(block.get("text"), str)
    )
    if not text.strip():
        raise EvaluationError("Model response did not contain evaluable text.")
    return text


def request_anthropic(model, prompt, question, api_key):
    payload = post_json(ANTHROPIC_URL, {
        "model": model, "system": prompt, "messages": [{"role": "user", "content": question}],
        "max_tokens": MAX_OUTPUT_TOKENS,
    }, {"x-api-key": api_key, "anthropic-version": "2023-06-01"})
    if not isinstance(payload, dict) or payload.get("stop_reason") not in ("end_turn", "stop_sequence"):
        raise EvaluationError("Model response did not complete.")
    content = payload.get("content")
    if not isinstance(content, list):
        raise EvaluationError("Model response did not contain evaluable text.")
    text = " ".join(block["text"] for block in content
                    if isinstance(block, dict) and block.get("type") == "text"
                    and isinstance(block.get("text"), str))
    if not text.strip():
        raise EvaluationError("Model response did not contain evaluable text.")
    return text


def ollama_json(path, body=None):
    # A direct loopback connection keeps prompts off proxies and refuses redirects.
    connection = HTTPConnection("127.0.0.1", 11434, timeout=120)
    try:
        if body is None:
            connection.request("GET", path)
        else:
            connection.request("POST", path, json.dumps(body).encode("utf-8"),
                               {"Content-Type": "application/json"})
        response = connection.getresponse()
        if response.status != 200:
            raise EvaluationError(f"Local Ollama returned HTTP {response.status}.")
        payload = json.load(response)
        if not isinstance(payload, dict):
            raise EvaluationError("Local Ollama did not return a JSON object.")
        return payload
    except (OSError, HTTPException, ValueError) as error:
        raise EvaluationError("Could not read local Ollama at 127.0.0.1:11434.") from error
    finally:
        connection.close()


def local_model_digest(model, installed):
    tag = model if ":" in model else f"{model}:latest"
    for entry in installed:
        if not isinstance(entry, dict) or entry.get("name") != tag:
            continue
        if entry.get("remote_model") or entry.get("remote_host"):
            raise EvaluationError("The selected Ollama model is hosted in the cloud. Choose a downloaded model.")
        digest = entry.get("digest", "")
        if isinstance(digest, str) and re.fullmatch(r"[a-f0-9]{64}", digest):
            return digest
    raise EvaluationError("The selected Ollama model is not installed locally. Pull it before running the evaluation.")


def request_ollama(model, prompt, question):
    payload = ollama_json("/api/chat", {
        "model": model, "stream": False,
        "messages": [{"role": "system", "content": prompt}, {"role": "user", "content": question}],
        "options": {"num_predict": MAX_OUTPUT_TOKENS, "temperature": 0, "seed": 11},
    })
    if payload.get("done") is not True or payload.get("done_reason") == "length":
        raise EvaluationError("Model response did not complete.")
    message = payload.get("message")
    text = message.get("content") if isinstance(message, dict) else None
    if not isinstance(text, str) or not text.strip():
        raise EvaluationError("Model response did not contain evaluable text.")
    return text


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def compare(args, report):
    prompts = {
        "baseline": load_text(args.baseline, MAX_PROMPT_BYTES, "baseline prompt"),
        "candidate": load_text(args.candidate, MAX_PROMPT_BYTES, "candidate prompt"),
    }
    suite = load_text(args.cases, 350_000, "test suite")
    cases = load_cases(suite)
    report.update(
        suite_sha256=digest(suite),
        baseline={"commit": args.base_sha, "prompt_sha256": digest(prompts["baseline"]), "model": args.model},
        candidate={
            "commit": args.head_sha,
            "prompt_sha256": digest(prompts["candidate"]),
            "model": args.candidate_model or args.model,
        },
    )
    if args.fixtures:
        if args.model or args.candidate_model:
            raise EvaluationError("Choose fixtures or live models for a comparison.")
        fixtures = parse_json(load_text(args.fixtures, 350_000, "fixtures"), "Fixtures")
        if not isinstance(fixtures, dict) or set(fixtures) != {case["id"] for case in cases}:
            raise EvaluationError("Fixtures must provide outputs for the full test suite.")
    elif not args.model:
        raise EvaluationError("A model is required for a live comparison.")
    elif args.provider == "ollama":
        installed = ollama_json("/api/tags").get("models")
        if not isinstance(installed, list):
            raise EvaluationError("Could not list models installed in local Ollama.")
        for side in prompts:
            report[side]["model_digest"] = local_model_digest(report[side]["model"], installed)
    else:
        key_name = PROVIDER_KEYS[args.provider]
        api_key = os.environ.get(key_name)
        if not api_key:
            raise EvaluationError(f"Set {key_name} to use the selected provider.")

    rows = []
    for case in cases:
        row = {"id": case["id"]}
        for side in prompts:
            try:
                if args.fixtures:
                    answers = fixtures[case["id"]]
                    reply = answers.get(side) if isinstance(answers, dict) else None
                    if not isinstance(reply, str) or not reply.strip():
                        raise EvaluationError("Fixture answer is missing.")
                elif args.provider == "ollama":
                    reply = request_ollama(report[side]["model"], prompts[side], case["input"])
                else:
                    adapter = request_response if args.provider == "openai" else request_anthropic
                    reply = adapter(report[side]["model"], prompts[side], case["input"], api_key)
            except EvaluationError as error:
                raise EvaluationError(f"{case['id']} ({side}): {error}") from error
            row[side] = {"failed_assertions": score(reply, case)}
        row["regressed"] = not row["baseline"]["failed_assertions"] and bool(row["candidate"]["failed_assertions"])
        rows.append(row)

    baseline_passed = sum(not row["baseline"]["failed_assertions"] for row in rows)
    candidate_passed = sum(not row["candidate"]["failed_assertions"] for row in rows)
    regressions = sum(row["regressed"] for row in rows)
    policy_passed = regressions == 0 and candidate_passed / len(rows) >= args.min_pass_rate
    report.update(
        total_cases=len(rows), baseline_passed=baseline_passed, candidate_passed=candidate_passed,
        regressions=regressions, cases=rows, outcome="pass" if policy_passed else "policy_failed",
    )


def markdown(report):
    outcome = {
        "pass": "Policy passed",
        "policy_failed": "Policy failed",
        "incomplete": "Evaluation incomplete",
    }[report["outcome"]]
    lines = [f"## LLM Eval Agent — {outcome}", ""]
    if report["mode"] == "fixture":
        lines += ["Synthetic fixture evaluation with prewritten replies.", ""]
    else:
        lines += [f"Live evaluation · Provider `{report['provider']}`", ""]
    if report["outcome"] == "incomplete":
        return "\n".join([*lines, report["reason"], "", "Re-run after correcting the issue.", ""])
    lines += [
        f"Baseline **{report['baseline_passed']}/{report['total_cases']}** · "
        f"Candidate **{report['candidate_passed']}/{report['total_cases']}** · Regressions **{report['regressions']}**",
        "",
        f"Policy requires zero regressions and at least {report['minimum_candidate_pass_rate']:.2%} candidate passes.",
        "", "| Case | Baseline | Candidate | Changes |", "| --- | --- | --- | --- |",
    ]
    for case in report["cases"]:
        baseline = ", ".join(case["baseline"]["failed_assertions"]) or "Pass"
        candidate = ", ".join(case["candidate"]["failed_assertions"]) or "Pass"
        change = "Regression" if case["regressed"] else ""
        lines.append(f"| `{case['id']}` | {baseline} | {candidate} | {change} |")
    lines += ["", f"Suite SHA-256 `{report['suite_sha256']}`"]
    for name in ("baseline", "candidate"):
        revision = report[name]["commit"]
        if revision:
            lines.append(f"- {name.capitalize()} commit `{revision}`")
        if model := report[name]["model"]:
            lines.append(f"- {name.capitalize()} model `{model}`")
        if model_digest := report[name].get("model_digest"):
            lines.append(f"- {name.capitalize()} model digest `{model_digest}`")
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--candidate", required=True, type=Path)
    parser.add_argument("--cases", required=True, type=Path)
    parser.add_argument("--fixtures", type=Path)
    parser.add_argument("--provider", choices=["openai", "anthropic", "ollama"], default="openai")
    parser.add_argument("--model")
    parser.add_argument("--candidate-model")
    parser.add_argument("--base-sha")
    parser.add_argument("--head-sha")
    parser.add_argument("--min-pass-rate", type=float, default=1.0)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--summary", type=Path)
    args = parser.parse_args(argv)
    if not 0 <= args.min_pass_rate <= 1:
        parser.error("--min-pass-rate must be between 0 and 1.")
    for revision in (args.base_sha, args.head_sha):
        if revision and not re.fullmatch(r"[0-9a-f]{40}", revision):
            parser.error("Commit revisions must be full lowercase Git SHAs.")
    for model in (args.model, args.candidate_model):
        if model and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:/-]{0,127}", model):
            parser.error("Model identifiers must contain only letters, numbers, hyphens, underscores, periods, slashes, or colons.")

    report = {
        "schema_version": 1,
        "mode": "fixture" if args.fixtures else "live",
        "minimum_candidate_pass_rate": args.min_pass_rate,
        "maximum_regressions": 0,
    }
    if not args.fixtures:
        report["provider"] = args.provider
    try:
        compare(args, report)
    except EvaluationError as error:
        report.update(outcome="incomplete", reason=str(error))

    summary = markdown(report)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if args.summary:
        args.summary.write_text(summary, encoding="utf-8")
    else:
        print(summary, end="")
    return {"pass": 0, "policy_failed": 1, "incomplete": 2}[report["outcome"]]


if __name__ == "__main__":
    raise SystemExit(main())
