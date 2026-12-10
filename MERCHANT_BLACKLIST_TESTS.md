# Merchant blacklist functional tests

Run only in DEV or UAT using dedicated, disposable fixtures. Configure the
environment secrets for the internal Merchant API and install `pymongo` in the
test environment. Set `PARI_MERCHANT_BLACKLIST_MONGO_URI` through your local or CI
secret configuration. It must point to the same test environment as the API.
Mongo permissions must allow reading test merchants and inserting and deleting
temporary entries in the existing blacklist collection.

- Use separate published Bonus Valore and Bonus Decoder test initiatives.
  Set `merchantsBlacklist=true` on Valore and leave it off for Decoder.
- The blocked merchant must pass ATECO for both initiatives and have no existing
  enrollment in either. The control merchant must pass ATECO for Valore and be
  unenrolled. Both need CF and VAT number and no pre-existing active Valore entry.
- The ATECO-denied merchant must fail ATECO for Valore, have no blacklist match,
  and be visible in the available-initiatives response.
- Use fresh fixtures for each full run. Two successful enrollments are persisted.
  The tests clean up only the blacklist documents they insert.

```bash
PARI_TARGET_ENV=dev behave --tags=@merchant_blacklist \
  -D run_merchant_blacklist=true \
  -D merchant_blacklist_initiative_id='<valore-id>' \
  -D merchant_blacklist_decoder_id='<decoder-id>' \
  -D merchant_blacklist_blocked_id='<blocked-merchant-id>' \
  -D merchant_blacklist_control_id='<eligible-merchant-id>' \
  -D merchant_blacklist_ateco_denied_id='<ateco-denied-merchant-id>'
```

The feature covers CF-only and VAT-only matches with both fields populated,
GET/PUT rejection without enrollment, successful enrollment, retention after
blacklisting, isolation from Decoder, and an ATECO-only rejection. It exercises
the Merchant API; rendering of labels and modals is a separate frontend check.
