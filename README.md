# IDPay Functional Testing

Functional tests of the PARI/IDPay platform. The repository has two independent test
projects, each in its own folder with its own configuration, dependencies and README.

| | Backend BDD tests | UX/UI tests |
|---|---|---|
| Folder | [`be/`](be/README.md) | [`ux-ui/`](ux-ui/README.md) |
| What | backend APIs | portals in the browser, end to end |
| Tools | behave (Python) | Cucumber with Playwright (TypeScript) |
| Tests | `be/bdd/features` | `ux-ui/features` |
| Workflow | `.github/workflows/test-run-bdd.yaml` | `.github/workflows/test-run-ux-ui.yaml` |
| Report | Allure, `/bdd/` | Allure, `/reports/<run>/` |

## How to run the backend tests

```bash
cd be
pipenv sync --dev
PARI_FEATURE_INITIATIVE=bonus_decoder pipenv run behave --tags bonus_decoder
```

On Windows PowerShell: `$env:PARI_FEATURE_INITIATIVE="bonus_decoder"; pipenv run behave --tags bonus_decoder`.

Details, configuration and examples: [be/README.md](be/README.md).

## How to run the UX/UI tests

```bash
cd ux-ui
npm ci
npx playwright install chromium
npm run ux-ui:run
```

Details, credentials and the demo with video: [ux-ui/README.md](ux-ui/README.md).

## When tests run in CI

`.github/workflows/test-run.yaml` is the entry point for both; `checks.yaml` runs the quick offline checks on pull requests.

| When | Backend | UX/UI |
|---|---|---|
| Pull request | `requirements.txt` check (no remote tests) | lint, type check, Cucumber dry-run (no remote tests) |
| Merge queue (approved PR) | all | nothing |
| Every morning at 6 (Europe/Rome) | all (uat) | all portals (uat) |
| Every evening at 18 (Europe/Rome) | nothing | all portals (dev) |
| Every evening at 19 (Europe/Rome) | all (dev) | nothing |
| Manual: **Actions > test-run > Run workflow** | `test_type: be` or `all`, then the `BE:` options | `test_type: ux-ui` or `all`, then the `UX/UI:` options |

## Shared

- Secrets: one Key Vault secret `pari-feature-secrets.json` for both; the portals for UX/UI tests are under
  `ui_targets`. `conf/` at the root holds what both use: `settings.yaml` (`SECRET_PATH`, `TARGET_ENV`,
  overridden by `PARI_SECRET_PATH` and `PARI_TARGET_ENV`), the secret template and, locally,
  `pari-feature-secrets.json` (ignored by git).
- `be/util/sanitize-allure-results.py` also sanitizes the UX/UI Allure results.
- `.pre-commit-config.yaml` (run `pre-commit run --all-files` from the root).
- `tools/scenario_parser.py`: builds the docs site (https://pagopa.github.io/idpay-functional-testing/docs)
  with the scenarios of `be/bdd/features` and `ux-ui/features` (workflow `doc-page.yaml`, on push to `main`).
  Locally, from the root (needs `behave`, `pyyaml`, `mkdocs-material`):

  ```bash
  python tools/scenario_parser.py --page-name "PARI Functional Testing" --repo-name idpay-functional-testing \
    --source "BDD tests=be/bdd/features" --source "UX/UI tests=ux-ui/features" \
    --guide "BDD tests=RDB guide=be/docs/rdb.md" --guide "BDD tests=Family guide=be/docs/family.md"
  mkdocs serve -f .docs-build/mkdocs.yml
  ```
