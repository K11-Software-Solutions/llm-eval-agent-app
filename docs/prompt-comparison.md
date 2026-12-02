# Compare prompt revisions in GitHub

Use the pilot runner to compare a pull request's prompt with the approved baseline. Both variants answer the same test cases. The runner records what passed, which cases regressed, and the exact commits and test-suite fingerprint used for review.

This comparison runs in your GitHub Actions workflow. The installed GitHub App's existing checks use the model and dataset configured on its service. Keep the two check names distinct in your merge policy.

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
4. Put the provider key in the environment's `OPENAI_API_KEY` secret. Set `LLM_EVAL_MODEL` as a variable to the approved OpenAI model ID. A pinned model ID helps you reproduce comparisons. Optionally set `LLM_EVAL_CANDIDATE_MODEL` to compare a model change as well.
5. Open a same-repository PR that changes the prompt. In **Actions**, choose **LLM Eval Agent prompt comparison**, click **Run workflow** from the default branch, and enter the pull request number. Open the resulting check on the PR's tested commit. Run the comparison again after a push or baseline change.

The workflow uses its trusted checkout to run the evaluator. It fetches the baseline prompt and case suite at the base SHA, and the candidate prompt at the head SHA. The candidate file is provided to the model as text. Approve the comparison only for prompts and cases whose contents your team is authorized to send to its model provider. [GitHub Actions secure use](https://docs.github.com/en/actions/reference/security/secure-use) · [OpenAI Responses API](https://developers.openai.com/api/reference/resources/responses/methods/create)

## Read the check

Cases use deterministic, case-insensitive phrase checks after whitespace normalization. Each case has an ID, an input, and at least one `must_contain` or `must_not_contain` phrase. Review case results against the suite and use human review for judgment that a phrase check cannot capture.

| Result | What to do |
| --- | --- |
| Policy passed | Confirm that the suite covers the behavior this PR changes and that the check matches its latest commit. |
| Policy failed | Inspect the regressed case IDs and the reported assertion type. Fix the prompt or model configuration and rerun. |
| Evaluation incomplete | Resolve the input or provider error and rerun before relying on the result. |

The check is advisory by default. It publishes the case IDs, counts, failure types, commits, model IDs, and suite fingerprint. The runner does not write prompts, case inputs, or raw replies to the report. The workflow stores redacted JSON and Markdown evidence with the run. Start with approved redacted or synthetic data. Keep case IDs free of personal or confidential information.

The default policy requires zero regressions and all candidate cases to pass. Adjust `--min-pass-rate` in the trusted workflow only after agreeing on the policy with your reviewers. For a required check, set the trusted repository or environment variable `LLM_EVAL_ENFORCE` to `true`, run the workflow successfully, then select **LLM Eval Agent / Prompt comparison** in your branch rules. Keep the advisory check outside required checks. Dispatch a run for every new PR commit on a branch that requires it.

## Control usage

Each completed run makes two model calls per case across up to 50 cases. Each response is capped at 512 output tokens. Set an appropriate provider budget and GitHub workflow permissions for your team. Start with a small suite and expand it after reviewing costs and results.

[Request a paid pilot](https://k11softwaresolutions.com/products/llm-eval-agent#paid-pilot) for help choosing cases, setting up GitHub, and handing the check over to your reviewers.
