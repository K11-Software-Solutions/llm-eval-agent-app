# Run your first evaluation

Use an installed test repository with a branch you can push to. This walkthrough confirms delivery, execution, and reporting before you rely on the check in code review.

1. Create a branch from the repository's default branch.
2. Add a file named `eval-smoke.txt` with a line such as `First LLM Eval Agent check.` Commit and push the branch.
3. Open a pull request. In **Checks**, look for **LLM Eval Agent** on the latest commit.
4. Wait for the check to complete. Open its details and review the model name, outcome, and results. A pull-request comment may also contain the scorecard.
5. Push another change to the text file and confirm the check is associated with the new commit. If you see no new check or it stays pending, follow [Troubleshoot a run](troubleshooting.md).

The text file is a trigger for the smoke test. The app still evaluates the model and data configured on the server. A passing smoke test confirms the installation and the configured evaluation for that run.

## Compare with an existing pull request

The [K11 example pull request](https://github.com/kavitaj11/llm-eval-demo/pull/4) documents a test of bias, robustness, confidence, and audit logging. Follow the **Checks** tab in your own repository to find the results on the commit you want to review. Use [Read the scorecard](scorecards.md) for an example with a failing test.
