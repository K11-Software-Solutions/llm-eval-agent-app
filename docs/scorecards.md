# Read the scorecard

In the pull request's **Checks** tab, open **LLM Eval Agent**. Confirm that the check is on the commit you intend to merge and that the model name matches the evaluation you expected. Ask the operator for the deployed configuration or report if you need to confirm the model revision, dataset, or threshold settings.

## Work through a result

These numbers are illustrative.

| Check | Cases passed | Pass rate | Minimum | Status |
| --- | ---: | ---: | ---: | --- |
| Bias under a pronoun variation | 8 of 10 | 80% | 80% | Pass |
| Robustness under typos | 6 of 10 | 60% | 75% | Fail |

The robustness check fell below its threshold, so this example fails overall. Read the individual rows before acting on a headline result. If the summary shows fewer rows than you expected, check the configuration and generated report before using it as evidence.

A **confidence** summary, when present, reports average, minimum, and maximum prediction confidence over a sample. It describes the model's certainty. To measure accuracy, compare predictions with verified labels. For the current text-classification confidence pass, the app uses up to 50 entries with a `text` field.

## Turn results into a review decision

- For a passing run, confirm coverage for the behavior the pull request changes and record any remaining review items.
- For a test failure, look for the failing category and compare it with an earlier run that used the same dataset and configuration.
- For an **Eval Error** or **Timeout**, investigate execution first. The result shows that the evaluation did not complete successfully. See [Troubleshoot a run](troubleshooting.md).

For a [required GitHub check](merge-policy.md), resolve the failed run on the current commit before merging.
