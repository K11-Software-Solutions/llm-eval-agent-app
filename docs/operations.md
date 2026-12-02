# Run locally or self-host

## Run a local evaluation

Clone the [source repository](https://github.com/K11-Software-Solutions/llm-eval-agent-app), then open a terminal in its root. The Dockerfile uses Python 3.11. Use a virtual environment and install the runtime requirements before running the CLI.

~~~bash
python -m pip install -r requirements.txt
python scripts/run_eval.py --config config/config.yaml --data data/sample_data.jsonl --test-id first-local-eval
python scripts/run_eval.py --report first-local-eval
~~~

The first run may download the configured model. Use `python scripts/run_eval.py --list` to list previous runs. Reports are written under `results/<run-id>/`. Choose a new run ID for each comparison so the reports stay separate. A local run writes local output and does not create a GitHub check.

## Operate your own GitHub App

1. Deploy the FastAPI service from the repository using its Dockerfile, or start `app.main:app` with Uvicorn. Configure access for operators and use HTTPS for GitHub webhook delivery.
2. Register your GitHub App and subscribe to **Pull request** events. Use **Read and write** for **Checks** and **Pull requests**, with **Read-only** access to **Contents** and **Metadata**.
3. Point the GitHub webhook at `https://<your-service>/github/webhook`. Set the same webhook secret in GitHub and in the service's `GITHUB_WEBHOOK_SECRET` setting. Configure `GITHUB_APP_ID` and the private key using `GITHUB_PRIVATE_KEY_PATH` or `GITHUB_PRIVATE_KEY`. Keep private key material in your deployment's secret store.
4. Check that `GET /health` responds, then install the app on a test repository and [run a smoke pull request](first-run.md). An HTTP health response confirms the service started. The smoke pull request verifies delivery and evaluation.
5. Choose persistent locations for datasets, reports, and audit records when you need them across restarts. Restrict administrative and data routes to authorized operators. Review retention and GitHub visibility before working with real data.

The repository's `.env.example` file lists environment variable names. For an evaluation outside pull requests, configure `schedule.enabled` and a five-field `schedule.cron` in UTC. Scheduled runs write reports and audit records on the service.
