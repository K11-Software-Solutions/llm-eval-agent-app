# How the app works

1. A pull request is opened, updated with a push, or reopened. GitHub sends an event to the installed app.
2. The app checks the list of changed file paths. If at least one path matches the patterns below, it creates a Check Run named **LLM Eval Agent** for the pull request's latest commit.
3. The server runs LangTest with the model, data, and thresholds selected by the deployment. It updates the check and attempts to post a pull-request comment with the scorecard.
4. The deployment records run details that operators can use to compare runs. GitHub can require a successful check if an administrator configures the target branch accordingly.

## Which changes trigger a run?

The app looks for `.yaml`, `.yml`, `.json`, `.txt`, or `prompt` anywhere in the changed file path. It ignores capitalization. A pull request without a matching path can have no LLM Eval Agent check.

!!! important "The file change starts the evaluation"
    The app uses the deployment's model and dataset. Editing a prompt or model configuration in the target pull request does not replace those inputs. Ask the operator which model revision and dataset were used when you need evidence about an actual change.

## What is measured?

The bundled configuration enables **bias** and **robustness** checks. The bias check measures behavior under a pronoun variation. The robustness check measures behavior under a typo variation. Operators can enable the supported gender F1 **fairness** check when the model and labeled dataset support it. A separate confidence summary may be available for compatible models.

See [Configure models and test data](configuration.md) for supported options and [Read the scorecard](scorecards.md) for what reviewers should verify.
