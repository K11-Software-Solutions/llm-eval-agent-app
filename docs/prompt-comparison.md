# Compare prompt revisions in GitHub

Use the pilot runner to compare a pull request's prompt with the approved baseline. Both variants answer the same test cases. The runner records what passed, which cases regressed, and the exact commits and test-suite fingerprint used for review.

This comparison runs in your GitHub Actions workflow. The installed GitHub App's existing checks use the model and dataset configured on its service. Keep the two check names distinct in your merge policy.

## Live Ollama demo

The demo starts Ollama on a GitHub-hosted runner, downloads Llama 3 8B (`llama3:8b`), and generates six replies across three cases. Ollama cloud inference is disabled. The workflow requires no model account, model API key, or Ollama installation on your computer.

The baseline passed **3 of 3** cases and the candidate passed **2 of 3**. The advisory check caught the deliberate change from a 30-day return window to 60 days. The order look-up and damaged-package cases passed on both revisions.

[View the GitHub scorecard](https://github.com/kavitaj11/llm-eval-demo/pull/6/checks?check_run_id=144289980515) · [View the completed workflow run and redacted evidence](https://github.com/kavitaj11/llm-eval-demo/actions/runs/47116521961)

### Rerun without a model API key

1. Open the [LLM Eval Agent Ollama pilot workflow](https://github.com/kavitaj11/llm-eval-demo/actions/workflows/llm-pilot.yml) and select **Run workflow**.
2. Choose branch `main`, leave the pull request number set to `6`, and select **Run workflow** again.
3. Open the new Actions run for the summary and evidence, or open **Checks** on [draft PR #6](https://github.com/kavitaj11/llm-eval-demo/pull/6). The workflow fetches the current baseline and candidate and generates fresh replies on each run.

GitHub requires write access to run the workflow in the demo repository. To run it in your own fork, enable Actions in the fork, create a branch from its `main`, and change `30 days` to `60 days` in `pilot/support-policy.md`. Open a pull request from that branch into `main` **in your fork**. Run the workflow in the fork and enter the number of your pull request. [GitHub manual workflow instructions](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow)

## Run the synthetic example

Run the command below from the root of the app repository with Python 3.11 or later.

~~~sh
python scripts/compare_prompts.py --baseline examples/prompt-comparison/baseline.txt --candidate examples/prompt-comparison/candidate.txt --cases examples/prompt-comparison/cases.json --fixtures examples/prompt-comparison/fixtures.json --output evidence.json --summary summary.md
~~~

The fictional support assistant's baseline says eligible returns are allowed within 30 days. The candidate says 60 days. The prewritten replies produce **3 of 3** baseline passes, **2 of 3** candidate passes, and **one regression**. The expected exit code is 1. Open `summary.md` to see the same review format the workflow posts to GitHub. Fixture mode makes zero model API calls.

## Set up a test repository

1. Copy `scripts/compare_prompts.py` to the test repository's protected default branch.
2. Put the approved text prompt at `prompts/support.txt` and the labeled cases at `eval/cases.json` on that branch. Use the [fictional example files](https://github.com/K11-Software-Solutions/llm-eval-agent-app/tree/master/examples/prompt-comparison) to check the format. Update the two file paths in the workflow if your repository uses different locations.
3. Copy `examples/prompt-comparison/github-actions.yml` into the test repository as `.github/workflows/llm-prompt-comparison.yml`. Protect the `llm-eval-pilot` environment so it can deploy only from the trusted default branch. Use environment reviewers if your GitHub plan supports them.
4. In **Settings → Environments → llm-eval-pilot**, set the `LLM_EVAL_PROVIDER` and `LLM_EVAL_MODEL` variables and add the matching secret if needed. Optionally set `LLM_EVAL_CANDIDATE_MODEL` to compare two models from the same provider. Use a pinned model ID when your provider offers one.
5. Open a same-repository PR that changes the prompt. In **Actions**, choose **LLM Eval Agent prompt comparison**, click **Run workflow** from the default branch, and enter the pull request number. Open the resulting check on the PR's tested commit. Run the comparison again after a push or baseline change.

| `LLM_EVAL_PROVIDER` | `LLM_EVAL_MODEL` | Environment secret |
| --- | --- | --- |
| `openai` (default) | A Responses API model ID approved for your project | `OPENAI_API_KEY` |
| `anthropic` | A Claude Messages API model ID approved for your workspace | `ANTHROPIC_API_KEY` |
| `ollama` | A locally downloaded chat model tag such as `llama3:latest` | None |

The workflow uses its trusted checkout to run the evaluator. It fetches the baseline prompt and case suite at the base SHA, and the candidate prompt at the head SHA. The candidate file is provided to the model as text. Approve the comparison only for prompts and cases whose contents your team is authorized to send to its model provider. [GitHub Actions secure use](https://docs.github.com/en/actions/reference/security/secure-use) · [OpenAI Responses API](https://developers.openai.com/api/reference/resources/responses/methods/create) · [Claude Messages API](https://platform.claude.com/docs/en/api/messages/create)

### Use a local model

Start Ollama on the machine running the evaluation, with its HTTP API bound to `127.0.0.1:11434`. Download your chosen chat model first, for example with `ollama pull llama3:latest`. The runner checks for local weights before sending prompts and records the installed model digest. You can enable Ollama's local-only mode with `OLLAMA_NO_CLOUD=1` before starting the server. [Ollama local setup](https://docs.ollama.com/faq)

Run locally from the root of the app repository with the two example prompt files and three test cases.

~~~sh
python scripts/compare_prompts.py --baseline examples/prompt-comparison/baseline.txt --candidate examples/prompt-comparison/candidate.txt --cases examples/prompt-comparison/cases.json --provider ollama --model llama3:latest --output evidence.json --summary summary.md
~~~

To run Ollama within the GitHub scorecard workflow, make it available on the same trusted Actions runner. For a private repository with a self-hosted Linux runner, set the repository-level Actions variable `LLM_EVAL_RUNNER` to that runner's dedicated label. The machine needs GitHub CLI, Bash, jq, and support for the Python setup action. A GitHub-hosted runner is a separate machine with its own loopback interface. [GitHub runner selection](https://docs.github.com/en/actions/how-tos/write-workflows/choose-where-workflows-run/choose-the-runner-for-a-job)

## Read the check

Cases use deterministic, case-insensitive phrase checks after whitespace normalization. Each case has an ID, an input, and at least one `must_contain` or `must_not_contain` phrase. Review case results against the suite and use human review for judgment that a phrase check cannot capture.

| Result | What to do |
| --- | --- |
| Policy passed | Confirm that the suite covers the behavior this PR changes and that the check matches its latest commit. |
| Policy failed | Inspect the regressed case IDs and the reported assertion type. Fix the prompt or model configuration and rerun. |
| Evaluation incomplete | Resolve the input or provider error and rerun before relying on the result. |

The check is advisory by default. It publishes the case IDs, counts, failure types, commits, provider, model IDs, suite fingerprint, and local model digests when available. The runner does not write prompts, case inputs, or raw replies to the report. The workflow stores redacted JSON and Markdown evidence with the run. Start with approved redacted or synthetic data. Keep case IDs free of personal or confidential information.

The default policy requires zero regressions and all candidate cases to pass. Adjust `--min-pass-rate` in the trusted workflow only after agreeing on the policy with your reviewers. For a required check, set the trusted repository or environment variable `LLM_EVAL_ENFORCE` to `true`, run the workflow successfully, then select **LLM Eval Agent / Prompt comparison** in your branch rules. Keep the advisory check outside required checks. Dispatch a run for every new PR commit on a branch that requires it.

## Control usage

Each completed run makes two model calls per case across up to 50 cases. Each response is capped at 512 output tokens. Set an appropriate provider budget and GitHub workflow permissions for your team. Start with a small suite and expand it after reviewing costs and results.

[Request a paid pilot](https://k11softwaresolutions.com/products/llm-eval-agent#paid-pilot) for help choosing cases, setting up GitHub, and handing the check over to your reviewers.
