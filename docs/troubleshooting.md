# Troubleshoot a run

Start in the pull request's **Checks** tab. Confirm the latest commit, check name, and repository before comparing with an older scorecard.

| What you see | What to check next |
| --- | --- |
| No check appears | Confirm the app is installed on this repository. Verify that the pull request is open or was updated or reopened and that its changed files include a [triggering path](workflow.md#which-changes-trigger-a-run). An operator can check webhook delivery. |
| Check for an older commit only | Compare the commit SHA and confirm the delivery for the latest push. Review the current pull request's changed-file list. |
| Check stays in progress or times out | Ask the operator to inspect service logs for model download, resource constraints, and the configured `EVAL_TIMEOUT_SECONDS`. Use the run ID if available. |
| Check shows **Eval Error** | Check that the configured model and dataset are accessible to the service, that the data matches the task, and that the evaluator wrote a JSON report. |
| Check is complete but there is no comment | Use the Check Run as the result. An operator can verify pull-request comment permissions. |
| Model or dataset differs from your expectation | Verify the deployed `CONFIG_PATH` and the [dataset selection](configuration.md#select-the-dataset). A file change in the pull request triggers the check separately from changes to deployment inputs. |
| GitHub is waiting for a required check | Review the target branch rule and whether this change matched a trigger. [Check the merge policy](merge-policy.md) with the repository administrator. |

When reporting a problem, include the repository and pull request link, commit SHA, check status, and run ID if available. Include sanitized log excerpts and keep secrets, private datasets, and private evaluation output out of public issues.

[Open an issue in the app repository](https://github.com/K11-Software-Solutions/llm-eval-agent-app/issues).
