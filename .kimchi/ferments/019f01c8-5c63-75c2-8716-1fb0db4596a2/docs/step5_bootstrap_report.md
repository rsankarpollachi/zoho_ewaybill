# Step 5 — Bootstrap Auth Report

## Files created

| Path | Lines | Description |
|------|-------|-------------|
| `zoho_ewaybill/api/bootstrap.py` | 23 | Thin re-export of `bootstrap_from_authorization_code` as canonical `bootstrap_zoho_auth` |
| `zoho_ewaybill/tests/test_bootstrap.py` | 165 | 8 focused unit tests covering happy path and error paths |

## Test results

### `test_bootstrap` (new module)

```
Starting test run with parameters: site=canteen.localhost, app=zoho_ewaybill, module=zoho_ewaybill.tests.test_bootstrap, verbose=False, tests=(), force=False, profile=False, failfast=False, skip_before_tests=False, debug=False, selected_categories=[]
View detailed logs (using --verbose): /Users/rsankarpollachi/frappe-bench/logs/frappe.testing.log

Running 8 old-frappe-test-class-category tests for zoho_ewaybill

zoho_ewaybill.tests.test_bootstrap.TestBootstrapErrorPaths
   ✔  test_raises_on_http_error
   ✔  test_raises_on_missing_tokens_in_response
   ✔  test_raises_on_oauth_error_in_json
   ✔  test_rejects_missing_authorization_code
   ✔  test_rejects_missing_client_id
   ✔  test_rejects_missing_client_secret

zoho_ewaybill.tests.test_bootstrap.TestBootstrapHappyPath
   ✔  test_bootstrap_exchanges_code_and_persists_tokens
   ✔  test_bootstrap_sends_correct_post_payload

----------------------------------------------------------------------
Ran 8 tests in 0.055s

OK
```

### `test_zoho_client` (existing module)

```
Starting test run with parameters: site=canteen.localhost, app=zoho_ewaybill, module=zoho_ewaybill.tests.test_zoho_client, verbose=False, tests=(), force=False, profile=False, failfast=False, skip_before_tests=False, debug=False, selected_categories=[]
View detailed logs (using --verbose): /Users/rsankarpollachi/frappe-bench/logs/frappe.testing.log

Running 10 old-frappe-test-class-category tests for zoho_ewaybill

zoho_ewaybill.tests.test_zoho_client.TestZohoBooksClient401Retry
   ✔  test_401_refresh_failure_propagates
   ✔  test_401_refreshes_token_and_retries_once

zoho_ewaybill.tests.test_zoho_client.TestZohoBooksClient404
   ✔  test_404_raises_validation_error_with_friendly_message

zoho_ewaybill.tests.test_zoho_client.TestZohoBooksClientHappyPath
   ✔  test_get_invoice_returns_invoice_dict

zoho_ewaybill.tests.test_zoho_client.TestZohoBooksClientPreFlightChecks
   ✔  test_missing_invoice_id_raises
   ✔  test_missing_organization_id_raises

zoho_ewaybill.tests.test_zoho_client.TestZohoOAuth
   ✔  test_bootstrap_persists_tokens
   ✔  test_bootstrap_rejects_missing_code
   ✔  test_refresh_persists_new_access_token
   ✔  test_refresh_rejects_missing_refresh_token

----------------------------------------------------------------------
Ran 10 tests in 0.053s

OK
```

## Confirmation

- **New module passes:** 8/8 tests PASSED.
- **Existing module still passes:** 10/10 tests PASSED.

## Issues encountered

None. All files validated with `ast.parse`, both test suites passed on first run, and no existing files were modified.
