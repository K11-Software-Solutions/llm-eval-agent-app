# Configure models and test data

This chapter is for the operator of the evaluation service or the person running the local CLI. Reviewers who use the hosted app should check these inputs with the service operator.

## Start with a known configuration

The deployment reads `config/config.yaml` by default. Set `CONFIG_PATH` in the service environment to use a different file. The local runner accepts `--config` and `--data` for each run.

~~~yaml
models:
  - name: distilbert-base-uncased-finetuned-sst-2-english
    hub: huggingface
    type: text-classification

data:
  file: data/sample_data.jsonl
  format: jsonl

categories:
  - bias
  - robustness

thresholds:
  min_pass_rate: 0.80
  bias_min_pass_rate: 0.80
  robustness_min_pass_rate: 0.75

report:
  format: [json, html]
  dir: results
~~~

Rates use fractions. A threshold of `0.80` means 80%. The current evaluator selects the pronoun-replacement bias test and typo robustness test when the corresponding categories are enabled. To evaluate supported gender F1 fairness, include `fairness` in `categories` and set `thresholds.min_gender_f1_score` for an appropriate labeled dataset. Keep JSON reporting enabled for the GitHub scorecard.

## Select the dataset

For pull-request and scheduled runs, the service uses the most recently uploaded dataset if one has been selected and is still available. Otherwise it reads `DATA_FILE`, which defaults to `data/sample_data.jsonl`. Operators who share a deployment should coordinate data changes because the selection applies to that service.

The bundled text-classification data uses JSON Lines with one `text` and `label` record per line. Use a dataset compatible with your model task and supported checks. Keep sensitive records out of smoke tests and review how your deployment stores inputs, reports, and any GitHub summaries before using real data.

## Keep comparisons meaningful

Use the same dataset and thresholds across baseline and candidate runs. Record the model revision and any changes to evaluation inputs. When configuring several models, use the individual report directories to compare results per model. The GitHub summary combines results, and its confidence sample is computed for the first configured model.

See [Run locally or self-host](operations.md) to generate reports before changing a shared deployment.
