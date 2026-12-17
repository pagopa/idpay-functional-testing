# Copilot Instructions

This repository has two test projects, each with its own README for setup and commands:

- `be/`: Python 3.14.6 behave integration tests of the PARI/IDPay backend. Copilot instructions
  for these tests are in `../be/copilot-bdd-instructions.md` (applied to `be/**`).
- `ux-ui/`: Cucumber (Gherkin) tests of the portals, with TypeScript steps and Playwright as the
  browser library. See `ux-ui/README.md`.

Shared: `.github/workflows/test-run.yaml` (entry point of the test runs), `.github/workflows/checks.yaml`
(offline checks on pull requests), `tools/` (docs site generator and requirements check) and `conf/`:
`settings.yaml` (secrets path and target environment) and the Key Vault secret template
`pari-feature-secrets-template.json`.

Never commit populated secrets, tokens, certificates, private keys, environment identities or raw
reports. The secrets template contains placeholders and is only suitable for offline checks.
