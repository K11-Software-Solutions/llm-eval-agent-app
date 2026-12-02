# Install the GitHub App

You need a GitHub account that can install apps for the target repository. For an organization repository, an owner may need to approve the installation. Use a repository reserved for testing until you have reviewed the evaluation inputs and confirmed that the check runs.

1. Open the [LLM Eval Agent GitHub App](https://github.com/apps/llm-eval-agent).
2. Select **Install** and choose the GitHub account or organization that owns the repository.
3. Choose **Only select repositories** and select the test repository.
4. Review the requested permissions and complete the installation. The app reads pull-request file information and writes check results and comments.
5. Follow [Run your first evaluation](first-run.md) and confirm that the result appears on the expected commit.

Keep the first runs advisory. Once the team understands when the check appears and what it measures, an administrator can [configure merge policy](merge-policy.md).

## Manage an existing installation

In your GitHub account or organization settings, find **Installed GitHub Apps** and select **Configure** for LLM Eval Agent. Review the allowed repositories there. To remove it from a particular repository, remove that repository from the selected list and review any branch rules that require the check.

Use the [self-hosting instructions](operations.md) if your team needs to operate the service and control its evaluation data. For account-level access settings, see [Reviewing and modifying installed GitHub Apps](https://docs.github.com/en/apps/using-github-apps/reviewing-and-modifying-installed-github-apps).
