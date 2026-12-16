# Copilot Instructions

## Project and test execution

This repository has two test projects, each with its own README for setup and commands:

- `be/`: Python 3.14.6 behave integration tests of the PARI/IDPay backend. See `be/README.md`.
  Paths below are relative to `be/` and commands run from `be/`.
- `ux-ui/`: Cucumber (Gherkin) tests of the portals, with Playwright as the browser library. See `ux-ui/README.md`.

Shared: `.github/workflows/test-run.yaml` (entry point), `tools/scenario_parser.py` (docs site,
see `README.md`) and `conf/`: `settings.yaml` (secrets path and target environment) and the Key Vault
secret template `pari-feature-secrets-template.json`.

`archive/ranking` and `archive/family` preserve historical scenarios for possible reuse. They
are not active suites: do not remove them as unused code or add them to normal execution
without an explicit decision.

Use the secrets template only for offline checks; never commit populated secrets, tokens,
certificates, private keys, environment identities or raw reports. Keep `Pipfile`, `Pipfile.lock`
and `requirements.txt` consistent (`python3 tools/check_requirements.py` runs on pull requests).
The configured pre-commit hooks can rewrite files; review their changes.

## Architecture and configuration

`conf/configuration.py` exposes Dynaconf `settings` from `../conf/settings.yaml` and `settings.yaml`, and
`secrets` from the selected environment. Configuration fails explicitly for a missing
or empty environment. Keep API paths, timeouts, state constants and initiative
payloads in settings; keep URLs, credentials and environment-specific IDs in secrets.

`api/` is the thin HTTP transport layer: build URLs from settings and secrets,
set service-specific headers/certificates and return raw `requests.Response`
objects. Put reusable multi-call flows, polling, data generation and assertions in
`util/`. Reuse existing `retry_*`, onboarding and cleanup helpers rather than
duplicating API sequences or replacing polling with fixed sleeps.

## Initiative selection and lifecycle

Feature and scenario tags filter Behave scenarios. For the Bonus suites, execution
input `PARI_FEATURE_INITIATIVE` alone chooses the initiative configuration in
`bdd/environment.py::INITIATIVE_CONFIGS`; CLI and feature tags only filter scenarios.
The manual workflow defaults the initiative input to `all` and expands it into
separate matrix runs, each with a concrete initiative. Shared features may carry
both Bonus tags; this does not provision both configurations.

`Given the initiative is active` resolves the logical name to its deployed ID,
creates it when required and initializes scenario state. Generic onboarding steps
use `context.initiative_id`; Barcode steps use `context.product_gtin`. Other feature
tags matching `settings.initiatives` can trigger provisioning in `before_feature`.
When adding a new initiative, update its payload, selection and setup deliberately.

Tests create remote state. `bdd/environment.py` tracks newly created initiatives,
deletes them at the end of the run and coordinates reward-batch cleanup.
`util/rdb_cleanup.py` manages RDB scenario cleanup. Preserve
`KEEP_INITIATIVES_AFTER_TEST`, `KEEP_INITIATIVES_AFTER_FAILED_TEST` and
`PARI_REWARD_BATCH_CLEANUP`, including their failure-preservation semantics.
Do not run tests concurrently against shared initiatives; parallel workers need
isolated initiatives and cleanup. Inspect hook/cleanup failures separately from
business assertions, and do not claim an environment is clean from passing counts alone.

## Test authoring and reports

- Add endpoint-specific requests to the relevant `api/` module; reuse settings and
  secrets instead of literal hosts, credentials, paths or timeouts.
- Keep scenario state on Behave's `context`, initialized by existing setup steps.
  Extend the corresponding step module and reuse utilities before adding duplicates.
- Describe actions with separately asserted outcomes as attempts, for example
  `tries to authorize`, followed by the expected success or rejection assertion.
- Prefer one Given/When/Then flow: group preconditions, actions and outcomes.
  Alternate When/Then blocks only when an intermediate result is a prerequisite.
- Use Scenario Outline/Examples for business inputs such as roles, family members
  and invalid data, rather than selecting deployment configuration.
- Preserve asynchronous polling and meaningful assertions. Do not suppress failures
  or extend timeouts simply to obtain a passing result; diagnose the service state.
- `tools/scenario_parser.py` (repository root) generates MkDocs pages from active Gherkin of `be/` and `ux-ui/`. Change feature
  sources and steps, not generated `docs/index.md`, feature pages or `mkdocs.yml`.
  Keep the ranking archive outside the active docs and runner roots.
- Raw JSON/JUnit/Allure logs can contain identities and tokens. Keep them ignored,
  use `util/sanitize-allure-results.py` for published Allure artifacts as CI does,
  and include only sanitized evidence in committed reports.
