import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

from scripts import compare_prompts


EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "prompt-comparison"


class PromptComparisonTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        self.report = self.folder / "evidence.json"
        self.summary = self.folder / "summary.md"

    def compare(self, *options):
        exit_code = compare_prompts.main([
            "--baseline", str(EXAMPLE / "baseline.txt"),
            "--candidate", str(EXAMPLE / "candidate.txt"),
            "--cases", str(EXAMPLE / "cases.json"),
            "--output", str(self.report),
            "--summary", str(self.summary),
            *options,
        ])
        return exit_code, json.loads(self.report.read_text(encoding="utf-8"))

    def test_documented_example_flags_the_return_window_regression(self):
        exit_code, result = self.compare("--fixtures", str(EXAMPLE / "fixtures.json"))
        self.assertEqual(exit_code, 1)
        self.assertEqual(result["mode"], "fixture")
        self.assertEqual(result["outcome"], "policy_failed")
        self.assertEqual((result["baseline_passed"], result["candidate_passed"], result["regressions"]), (3, 2, 1))
        case = result["cases"][0]
        self.assertTrue(case["regressed"])
        self.assertEqual(case["candidate"]["failed_assertions"], [
            "missing_required_text_1", "contains_disallowed_text_1",
        ])
        self.assertNotIn("You can return eligible", self.summary.read_text(encoding="utf-8"))

    def test_incomplete_fixtures_never_have_pass_counts(self):
        fixtures = self.folder / "fixtures.json"
        fixtures.write_text("{}", encoding="utf-8")
        exit_code, result = self.compare("--fixtures", str(fixtures))
        self.assertEqual(exit_code, 2)
        self.assertEqual(result["outcome"], "incomplete")
        self.assertNotIn("candidate_passed", result)
        self.assertIn("Evaluation incomplete", self.summary.read_text(encoding="utf-8"))

    def test_zero_regressions_still_requires_minimum_candidate_pass_rate(self):
        fixtures = json.loads((EXAMPLE / "fixtures.json").read_text(encoding="utf-8"))
        fixtures["return-window"]["baseline"] = fixtures["return-window"]["candidate"]
        file = self.folder / "fixtures.json"
        file.write_text(json.dumps(fixtures), encoding="utf-8")
        exit_code, result = self.compare("--fixtures", str(file))
        self.assertEqual((exit_code, result["regressions"], result["outcome"]), (1, 0, "policy_failed"))
        exit_code, result = self.compare("--fixtures", str(file), "--min-pass-rate", "0.66")
        self.assertEqual((exit_code, result["outcome"]), (0, "pass"))

    def test_live_adapter_sends_both_prompts_and_keeps_raw_replies_out_of_evidence(self):
        replies = ("30 days", "order number", "specialist")
        responses = [
            io.BytesIO(json.dumps({
                "status": "completed",
                "output": [{"type": "message", "content": [
                    {"type": "output_text", "text": f"{text}. This raw reply stays private."},
                ]}],
            }).encode())
            for text in replies for _ in range(2)
        ]
        with patch.dict(os.environ, {"OPENAI_API_KEY": "mock-key"}), patch.object(
            compare_prompts, "urlopen", side_effect=responses,
        ) as provider:
            exit_code, result = self.compare(
                "--model", "baseline-test-model", "--candidate-model", "candidate-test-model",
                "--base-sha", "a" * 40, "--head-sha", "b" * 40,
            )
        self.assertEqual((exit_code, result["outcome"]), (0, "pass"))
        self.assertEqual(provider.call_count, 6)
        first, second = [json.loads(call.args[0].data) for call in provider.call_args_list[:2]]
        self.assertIn("30 days", first["instructions"])
        self.assertIn("60 days", second["instructions"])
        self.assertEqual(first["input"], second["input"])
        self.assertEqual(second["model"], "candidate-test-model")
        self.assertFalse(second["store"])
        self.assertEqual(second["max_output_tokens"], compare_prompts.MAX_OUTPUT_TOKENS)
        self.assertEqual(result["candidate"]["commit"], "b" * 40)
        self.assertNotEqual(result["baseline"]["prompt_sha256"], result["candidate"]["prompt_sha256"])
        self.assertNotIn("This raw reply", self.report.read_text(encoding="utf-8"))
        self.assertNotIn("How long do I have", self.summary.read_text(encoding="utf-8"))

    def test_provider_error_reports_incomplete_without_private_error_details(self):
        failure = HTTPError(compare_prompts.RESPONSES_URL, 429, "sensitive provider details", {}, None)
        with patch.dict(os.environ, {"OPENAI_API_KEY": "mock-key"}), patch.object(
            compare_prompts, "urlopen", side_effect=failure,
        ):
            exit_code, result = self.compare("--model", "baseline-test-model")
        self.assertEqual((exit_code, result["outcome"]), (2, "incomplete"))
        self.assertIn("HTTP 429", result["reason"])
        self.assertNotIn("sensitive provider details", result["reason"])

    def test_ollama_uses_local_weights_and_records_the_digest_without_a_key(self):
        local_model = {"name": "llama3:latest", "digest": "a" * 64}
        model_list = {"models": [local_model]}
        replies = ("30 days", "order number", "specialist")
        chats = [{"done": True, "message": {"content": text}} for text in replies for _ in range(2)]
        with patch.dict(os.environ, {}, clear=True), patch.object(
            compare_prompts, "ollama_json", side_effect=[model_list, *chats],
        ) as provider:
            exit_code, result = self.compare("--provider", "ollama", "--model", "llama3")
        self.assertEqual((exit_code, result["outcome"], result["provider"]), (0, "pass", "ollama"))
        self.assertEqual(provider.call_count, 7)
        provider.assert_any_call("/api/tags")
        path, payload = provider.call_args_list[2].args
        self.assertEqual(path, "/api/chat")
        self.assertIn("60 days", payload["messages"][0]["content"])
        self.assertFalse(payload["stream"])
        self.assertEqual(payload["options"]["num_predict"], compare_prompts.MAX_OUTPUT_TOKENS)
        self.assertEqual(result["candidate"]["model_digest"], local_model["digest"])

    def test_ollama_refuses_a_registered_cloud_model_before_sending_prompts(self):
        cloud_models = {"models": [{
            "name": "model:cloud", "digest": "a" * 64, "remote_host": "https://ollama.com",
        }]}
        with patch.object(compare_prompts, "ollama_json", return_value=cloud_models) as provider:
            exit_code, result = self.compare("--provider", "ollama", "--model", "model:cloud")
        self.assertEqual((exit_code, result["outcome"]), (2, "incomplete"))
        self.assertIn("hosted in the cloud", result["reason"])
        provider.assert_called_once_with("/api/tags")

    def test_anthropic_uses_messages_and_only_its_own_key(self):
        replies = ("30 days", "order number", "specialist")
        responses = [io.BytesIO(json.dumps({
            "stop_reason": "end_turn", "content": [{"type": "text", "text": text}],
        }).encode()) for text in replies for _ in range(2)]
        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": "mock-key"}, clear=True), patch.object(
            compare_prompts, "urlopen", side_effect=responses,
        ) as provider:
            exit_code, result = self.compare("--provider", "anthropic", "--model", "example-claude-model")
        self.assertEqual((exit_code, result["outcome"], result["provider"]), (0, "pass", "anthropic"))
        request = provider.call_args_list[0].args[0]
        self.assertEqual(request.full_url, compare_prompts.ANTHROPIC_URL)
        self.assertEqual(dict(request.header_items())["X-api-key"], "mock-key")
        payload = json.loads(request.data)
        self.assertIn("30 days", payload["system"])
        self.assertEqual(payload["messages"][0]["role"], "user")
