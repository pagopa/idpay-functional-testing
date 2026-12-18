# UX/UI tests (Cucumber + Playwright)

Gherkin scenarios of the portals, run with Cucumber. The steps are TypeScript and drive the
browser with Playwright. Run every command from `ux-ui/`. The backend tests are described in
[be/README.md](../be/README.md).

## Setup

Requires Node.js 22.12 or later (see `.nvmrc`).

```bash
cd ux-ui
npm ci
npx playwright install chromium
```

## Configuration

The tests read portal URLs and test users from the secrets file shared with the backend tests:
put it in `conf/pari-feature-secrets.json` (ignored by git; shape in
`conf/pari-feature-secrets-template.json`), or point `PARI_SECRET_PATH` to it. The environment
(`dev` or `uat`) is `TARGET_ENV` in `conf/settings.yaml`, overridden by `PARI_TARGET_ENV`. With
the secrets file no other configuration is needed.

Each portal in `ui_targets` has its `base_url` and its `users`. The login uses the first user of the
portal, or the one named by `UI_USER` (e.g. `invitalia_l2`). A user with `name` (merchant, producer)
also chooses that institution on Selfcare. `user_portal` has no `base_url`: each initiative in
`initiatives` has its own, and the run opens the first one, or the one of `UI_INITIATIVE`.

Without the secrets file, copy `.env.example` to `.env` (ignored by git) and set `UI_TARGET`,
`UI_BASE_URL`, `USER_USERNAME` and `USER_PASSWORD`. When the secrets file exists, its values win
and `.env` only fills what it lacks. The log prints the login URL
and the masked test user of each run.

## Run

```bash
npm run ux-ui:dry-run   # checks that every step is defined, no browser
npm run ux-ui:run       # every portal in ui_targets of the environment, one after the other
```

`UI_TARGET` limits the run to one portal (`organization_portal`, `merchant_portal`,
`merchant_point_of_sale_portal`, `product_portal`, `user_portal`). The run fails if any portal fails.

Options are environment variables. The simplest way, on every OS, is to add them to `.env`
(e.g. `UI_TAGS=@login`), or set them for a single run:

```powershell
# Windows PowerShell
$env:UI_TARGET="merchant_portal"; $env:PARI_TARGET_ENV="dev"; npm run ux-ui:run
$env:UI_TARGET="organization_portal"; $env:UI_USER="invitalia_l2"; npm run ux-ui:run
$env:UI_TAGS="@login"; npm run ux-ui:run
Remove-Item Env:UI_TARGET, Env:PARI_TARGET_ENV, Env:UI_USER, Env:UI_TAGS   # back to the defaults
```

```bash
# bash (Linux, macOS, Git Bash)
UI_TARGET=merchant_portal PARI_TARGET_ENV=dev npm run ux-ui:run
UI_TARGET=organization_portal UI_USER=invitalia_l2 npm run ux-ui:run
UI_TAGS='@login' npm run ux-ui:run
```

| Variable                           | Meaning                                                         |
| ---------------------------------- | --------------------------------------------------------------- |
| `UI_TARGET`                        | one portal only                                                 |
| `PARI_TARGET_ENV`                  | `dev` or `uat`, instead of `TARGET_ENV` in `conf/settings.yaml` |
| `UI_USER`                          | user of the portal in the secrets (default: the first one)      |
| `UI_INITIATIVE`                    | `user_portal`: initiative to open (default: the first one)      |
| `UI_INSTITUTION_NAME`              | institution to choose after login, instead of the user `name`   |
| `UI_TAGS`                          | extra Cucumber tag expression, e.g. `@login`                    |
| `HEADED=1`                         | shows the browser                                               |
| `UI_VIDEO`                         | `on` or `retain-on-failure` records videos                      |
| `UI_BROWSER`, `UI_BROWSER_CHANNEL` | `firefox` or `webkit`; `chrome` uses the installed Chrome       |

Reports:

- `cucumber-report/<portal>.html`: HTML report of each portal, with screenshots and videos;
- `allure-results-ux-ui/`: Allure results, `npx allure-commandline serve allure-results-ux-ui` (needs Java);
- `test-results/videos/`: recorded videos.

Lint and type check (they also run on every pull request with the dry-run):

```bash
npm run lint        # eslint + prettier
npm run lint:fix
npm run typecheck
```

## Writing scenarios

```text
ux-ui/
  features/<functionality>/*.feature   # Gherkin scenarios
  steps/*.steps.ts                     # step definitions, one file per functionality
  support/                             # browser, hooks (screenshots, videos, Allure)
  helpers/, utils/                     # login and portal configuration
  cucumber.js                          # profiles and tag filter
```

- Every feature has the tag of each portal it runs on: `@organization_portal` (Portale enti),
  `@merchant_portal` (Portale esercente), `@merchant_point_of_sale_portal` (Portale punto vendita),
  `@product_portal` (Portale prodotti), `@user_portal` (Portale utente).
  `UI_TARGET` selects the matching tag.
- A feature for every bonus has no bonus tag; a bonus-specific one has it (e.g. `@bonus_decoder`).
- `@ignore` excludes a scenario.
- One `When` per scenario, preparation in a `Given`, at least one `Then`.
- `Given the user is logged in to the portal` starts a scenario already logged in.

To record the steps of a new flow:
`npx playwright codegen --lang it-IT -o recordings/flow.ts <portal url>`
(`recordings/` is ignored by git; remove credentials before sharing it).

## CI

| When                                          | What runs                                                                                      |
| --------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| Pull request                                  | lint, type check and dry-run (`.github/workflows/checks.yaml`)                                 |
| Every day (Europe/Rome)                       | all scenarios, all portals: at 6:00 in uat, at 18:00 in dev                                    |
| Manual: **Actions > test-run > Run workflow** | `test_type: ux-ui` or `all`, `environment`, then the `UX/UI:` options (portal, tag expression) |

The workflow `.github/workflows/test-run-ux-ui.yaml` reads URL and credentials from the Key Vault
secret, runs the scenarios of each portal and uploads the Allure results as artifact
`ux-ui-test-results`. Runs from `main` publish the Allure report on GitHub Pages under
`/ux-ui/<env>/` (latest run, with history) and `/ux-ui/<env>/<run number>/`, linked from the UX/UI
section of the docs site.
