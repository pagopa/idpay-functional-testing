# Backend BDD tests (behave)

API tests of the PARI/IDPay backend, written in Gherkin and run with
[behave](https://behave.readthedocs.io/) (Python). Everything they need is in this
folder. **Run every command below from `be/`.**

End-to-end (UX/UI) tests of the portals are in [`../ux-ui`](../ux-ui/README.md).

## Folder layout

```text
be/
  bdd/features/          # Gherkin features: common_bonus_features, bonus_elettrodomestici, bonus_decoder
  bdd/steps/             # step definitions
  bdd/environment.py     # behave hooks: initiative setup and cleanup
  api/                   # HTTP calls to the services (one module per service)
  util/                  # reusable flows, polling, data generation, report sanitizing
  model/                 # payload models
  conf/                  # configuration code, initiatives.json
  settings.yaml          # BDD settings: API paths, timeouts, initiative payloads (Dynaconf)
  behave.ini             # behave configuration
  Pipfile, Pipfile.lock  # dependencies (requirements.txt kept in sync)
  tests/unit/            # offline unit tests of the utilities
  docs/                  # guides: RDB, family, merchant payment flow, reward batch counters (published in the docs site)
  archive/               # retired suites kept for reference (not run)
```

## 1. Setup

Requires Python 3.14 and pipenv.

```bash
cd be
pip install pipenv
pipenv sync --dev
```

## 2. Configuration

Tests run against the deployed environment selected by `PARI_TARGET_ENV` (default `uat`, from the
shared `../conf/settings.yaml`).
Credentials and environment IDs come from the secrets file `pari-feature-secrets.json`:

- in CI it is downloaded from Azure Key Vault;
- locally, put it in `conf/pari-feature-secrets.json` at the repository root (ignored by git) or set
  `PARI_SECRET_PATH`. `conf/pari-feature-secrets-template.json` shows its shape. A relative
  `PARI_SECRET_PATH` is looked up from the current folder, then from the repository root.

Never commit the secrets file.

## 3. Run the tests locally

`PARI_FEATURE_INITIATIVE` chooses the initiative (`bonus_elettrodomestici` or `bonus_decoder`);
`--tags` only filters which scenarios run.

```bash
# all scenarios of one bonus
PARI_FEATURE_INITIATIVE=bonus_decoder pipenv run behave --tags bonus_decoder --tags "not @ignore"

# one functionality (tag) of a bonus
PARI_FEATURE_INITIATIVE=bonus_elettrodomestici pipenv run behave --tags @onboarding --tags bonus_elettrodomestici

# one scenario by name
PARI_FEATURE_INITIATIVE=bonus_decoder pipenv run behave bdd/features/bonus_decoder/onboarding.feature --name "<scenario title>"

# JUnit report
PARI_FEATURE_INITIATIVE=bonus_decoder pipenv run behave --tags bonus_decoder --junit --junit-directory tests/reports/behave
```

PowerShell: set the variables first, e.g. `$env:PARI_FEATURE_INITIATIVE='bonus_decoder'`, then `pipenv run behave ...`.

### Offline checks (no remote calls)

```bash
PARI_SECRET_PATH=conf/pari-feature-secrets-template.json PARI_TARGET_ENV='<ENV>' pipenv run python -m unittest discover -s tests/unit -v
PARI_SECRET_PATH=conf/pari-feature-secrets-template.json PARI_TARGET_ENV='<ENV>' PARI_FEATURE_INITIATIVE=bonus_elettrodomestici pipenv run behave --dry-run
```

## 4. Run the tests in CI

Workflows: `.github/workflows/test-run.yaml` (entry point) calls `test-run-bdd.yaml`.

| When | What runs |
|---|---|
| Pull request | no remote tests; `checks.yaml` verifies that `requirements.txt` matches the Pipfile |
| Merge queue (approved PR) | all BDD scenarios, as in the morning run |
| Every morning at 6 (Europe/Rome) | all BDD scenarios, both bonuses, in uat |
| Every evening at 19 (Europe/Rome) | all BDD scenarios, both bonuses, in dev (report as run artifact; GitHub Pages only for uat) |
| Manual: **Actions > test-run > Run workflow** | `test_type: be`, `environment`, then the `BE:` options (`feature` tag, `initiative`, `reward_batch_cleanup`) |

With `feature=all` each bonus runs separately; scenarios without either bonus tag are outside that matrix.

## 5. Reports

- Allure report of the latest published `uat` run: https://pagopa.github.io/idpay-functional-testing/bdd/
  (per run: `/bdd/<run-number>/`). It shows the latest run, including tag-filtered runs:
  check the selected tag in the Actions run before comparing totals.
- Docs site generated from the features (BE and UX/UI): https://pagopa.github.io/idpay-functional-testing/docs
- Local runs never update GitHub Pages.

## 6. How initiatives are selected

The Bonus features use `INITIATIVE_CONFIGS` in `bdd/environment.py` for initiative names
and default product GTINs. `PARI_FEATURE_INITIATIVE` is the only input that selects the
initiative and must be one concrete name; the manual workflow expands `all` into one run
per initiative. A shared feature can carry both `@bonus_elettrodomestici` and
`@bonus_decoder` without provisioning both.

`Given the initiative is active` resolves the logical initiative name to its deployed ID,
provisions it if needed and initializes scenario state. Generic onboarding steps use
`context.initiative_id`; barcode steps with `default product GTIN` use `context.product_gtin`.
Newly provisioned initiatives are covered by cleanup and failure-preservation controls
(`KEEP_INITIATIVES_AFTER_TEST`, `KEEP_INITIATIVES_AFTER_FAILED_TEST`, `PARI_REWARD_BATCH_CLEANUP`).
Use `Scenario Outline` / `Examples` for business inputs (roles, family members, invalid
RDB data), not for environment configuration.

## More documentation

- [RDB BDD tests](docs/rdb.md): features, datasets and utilities
- [Family BDD tests](docs/family.md)
- [Merchant payment flow](docs/merchant-payment-flow.md), [Reward batch counter tests](docs/reward-batch-counter-tests.md)
- Active suites: `common_bonus_features`, `bonus_elettrodomestici`, `bonus_decoder`. The `ranking`
  suites are kept in [the ranking archive](archive/ranking/README.md) for possible Bonus Valore reuse.

The docs site with the scenarios of both BE and UX/UI tests is built by `tools/scenario_parser.py`
(see the [root README](../README.md#shared)).
