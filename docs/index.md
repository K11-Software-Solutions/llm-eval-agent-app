# LLM Eval Agent User Manual

![LLM Eval Agent product banner](assets/llm-eval-agent-banner.png)

LLM Eval Agent is an open-source GitHub App for running model evaluations during pull-request review. It runs the configured checks and records the outcome against a commit in GitHub. Reviewers can use the scorecard to decide what to investigate and whether there is enough evidence to merge.

| If you want to | Start here |
| --- | --- |
| Learn what starts a run and what the app evaluates | [How the app works](workflow.md) |
| Install the app and see a result in GitHub | [Install the GitHub App](install.md) and [Run your first evaluation](first-run.md) |
| Interpret a result and decide how to use it | [Read the scorecard](scorecards.md) and [Use the check in merge policy](merge-policy.md) |
| See a live scorecard and rerun the demo without a model API key | [Live Ollama demo](prompt-comparison.md#live-ollama-demo) |
| Compare the baseline and proposed prompt in GitHub Actions | [Compare prompt revisions in GitHub](prompt-comparison.md) |
| Control the model, dataset, and thresholds | [Configure models and test data](configuration.md) and [Run locally or self-host](operations.md) |
| Diagnose a missing or failed check | [Troubleshoot a run](troubleshooting.md) |

The walkthrough uses a small sentiment-classification dataset. Results from that example apply to the configured checks and inputs. Use test data that represents your own application before drawing conclusions about production behavior.

[Product page](https://k11softwaresolutions.com/products/llm-eval-agent) · [Source repository](https://github.com/K11-Software-Solutions/llm-eval-agent-app) · [Apache 2.0 license](https://www.apache.org/licenses/LICENSE-2.0)
