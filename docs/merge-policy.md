# Use the check in merge policy

GitHub enforces a required check through the target branch's protection or ruleset. The app supplies the result. Start with a small rollout so the team can separate a test failure from a delivery problem.

1. **Run in advisory mode.** Review successful and failed evaluations on a test repository. Record the model, dataset, and thresholds with the team's review policy.
2. **Review trigger coverage.** The app can skip pull requests without a matching file path. If the branch requires **LLM Eval Agent** for every pull request, a skipped run can leave GitHub waiting for the check. Apply a required rule only where the check reliably runs for the changes you intend to govern.
3. **Enable the rule deliberately.** In branch protection or the applicable ruleset, require the **LLM Eval Agent** check on the target branch. If GitHub offers a check source, select the app. Test the rule with a passing run, a failing run, and a change outside the trigger patterns.
4. **Keep review responsibilities clear.** Assign someone to investigate failures, review proposed threshold changes, and confirm the check is on the latest commit.

If the app is paused, removed, or moved to a different set of repositories, review the associated GitHub rules at the same time. See [About protected branches](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches).
