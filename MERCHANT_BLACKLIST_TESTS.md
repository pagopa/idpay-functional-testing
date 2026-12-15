# Merchant blacklist functional test

Run in DEV or UAT with the normal environment configuration and an existing test
merchant. The scenario calls only the internal available-initiatives GET. It
requires no Mongo connection, temporary blacklist entries, initiative IDs or
enrollment changes.

In GitHub, open **Actions → test-run → Run workflow** and select the branch
containing these changes. Choose `test_type=bdd`, `feature=merchant_blacklist`,
the target environment, and enter the existing merchant ID in
`merchant_blacklist_merchant_id`. The `initiative` selector does not apply.
The run uploads the isolated `allure-results-merchant_blacklist` artifact.

For only the merchant portal UI, choose `test_type=ui` and
`ui_target=Portale esercente`.

To run the blacklist scenario locally:

```bash
PARI_TARGET_ENV=dev behave --tags=@merchant_blacklist \
  -D run_merchant_blacklist=true \
  -D merchant_blacklist_merchant_id='<test-merchant-id>'
```

For each item returned on the requested page, the scenario checks that
`blacklisted` is a boolean and that a blacklisted initiative is
`NOT_ONBOARDABLE`. An empty page is valid. If there are no blacklisted items,
the second assertion does not exercise a positive blacklist match.

Scenarios that require a particular blacklist entry, ATECO configuration or
enrollment state are outside this state-independent functional check.
