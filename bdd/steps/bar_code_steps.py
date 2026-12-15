import datetime
import time
from decimal import Decimal
from zoneinfo import ZoneInfo

from behave import given
from behave import then
from behave import when

from api.idpay import get_transaction_detail
from api.idpay import post_create_payment_bar_code
from api.idpay import post_invoice_bar_code_merchant
from api.idpay import post_reversal_bar_code_merchant
from api.idpay import put_authorize_bar_code_merchant
from api.idpay import put_capture_bar_code_merchant
from api.idpay import put_invoice_bar_code_as_merchant
from api.idpay import wallet
from api.keycloak import get_client_credentials_token
from api.payment import patch_transaction_end_date
from api.payment import post_create_extended_payment_bar_code
from api.payment import post_update_expired_transactions_status
from conf.configuration import secrets
from conf.configuration import settings
from util.data_vault_utilities import tokenize_fc
from util.utility import get_io_token
from util.utility import get_merchant_access_token
from util.utility import retry_bar_code_transaction_cancellation
from util.utility import retry_wallet

wallet_statuses = settings.IDPAY.endpoints.wallet.statuses
INVOICE_CONTENT = b'%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF\n'
INVOICE_DOC_NUMBER = 'INV-0001'
REVERSAL_CONTENT = b'%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF\n'
REVERSAL_DOC_NUMBER = 'REV-0001'
UPDATED_INVOICE_CONTENT = b'%PDF-1.4\n% updated invoice\n%%EOF\n'
UPDATED_INVOICE_DOC_NUMBER = 'INV-0002'


def step_check_citizen_is_enabled_to_app_io_payment_method(context, citizen_name):
    # Every citizen onboarded to discount initiative is enabled to pay by Bar Code or QR Code
    # (considered as 'App IO Payment')
    token = get_io_token(context.citizens_fc[citizen_name])

    citizen_wallet = retry_wallet(expected=wallet_statuses.refundable, request=wallet, token=token,
                                  initiative_id=context.initiative_id, field='status', tries=3, delay=3)

    assert citizen_wallet.json()['nInstr'] == 1


@given('the citizen {citizen_name} creates the transaction {trx_name} by Bar Code')
@when('the citizen {citizen_name} creates the transaction {trx_name} by Bar Code')
@when('the citizen {citizen_name} creates a Bar Code voucher {trx_name} for {amount_euros} euros')
def step_citizen_create_bar_code(context, citizen_name, trx_name, amount_euros=None):
    voucher_amount_cents = None
    if amount_euros is not None:
        amount_cents = Decimal(amount_euros.replace(',', '.')) * 100
        assert amount_cents == amount_cents.to_integral_value(), f'Invalid euro amount: {amount_euros}'
        voucher_amount_cents = int(amount_cents)

    step_check_citizen_is_enabled_to_app_io_payment_method(context=context, citizen_name=citizen_name)
    token_io = get_io_token(context.citizens_fc[citizen_name])
    response = post_create_payment_bar_code(
        token=token_io,
        initiative_id=context.initiative_id,
        voucher_amount_cents=voucher_amount_cents,
        api_version='v2' if amount_euros is not None else None,
    )
    record_created_bar_code(context, citizen_name, trx_name, response)


@then('the Bar Code voucher {trx_name} has amount {voucher_cents:d} cents, wallet balance {balance_cents:d} cents and duration {expiration_seconds:d} seconds')
def step_check_created_bar_code_voucher(context, trx_name, voucher_cents, balance_cents, expiration_seconds):
    transaction = context.transactions[trx_name]
    assert transaction['voucherAmountCents'] == voucher_cents, transaction
    assert transaction['residualBudgetCents'] == balance_cents, transaction
    assert transaction['trxExpirationSeconds'] == expiration_seconds, transaction


@given('the citizen {citizen_name} creates the extended Bar Code transaction {trx_name} for {voucher_amount_cents:d} cents')
def step_citizen_create_extended_bar_code(context, citizen_name, trx_name, voucher_amount_cents):
    step_check_citizen_is_enabled_to_app_io_payment_method(context=context, citizen_name=citizen_name)
    user_id = tokenize_fc(fiscal_code=context.citizens_fc[citizen_name])
    response = post_create_extended_payment_bar_code(
        initiative_id=context.initiative_id,
        user_id=user_id,
        voucher_amount_cents=voucher_amount_cents,
    )
    transaction = record_created_bar_code(context, citizen_name, trx_name, response, user_id=user_id)
    assert transaction['voucherAmountCents'] == voucher_amount_cents, (
        f"Expected voucher amount {voucher_amount_cents}, got {transaction['voucherAmountCents']}"
    )


def record_created_bar_code(context, citizen_name, trx_name, response, user_id=None):
    assert response.status_code == 201, (
        f'Barcode creation failed: {response.status_code} {response.text}'
    )
    transaction = response.json()
    assert transaction['status'] == 'CREATED'
    citizen_fc = context.citizens_fc[citizen_name]
    transaction['userId'] = user_id if user_id is not None else tokenize_fc(fiscal_code=citizen_fc)
    context.transactions[trx_name] = transaction
    context.associated_citizen[trx_name] = citizen_fc
    return transaction


@given('a non-existent Bar Code transaction {trx_name}')
@given('the Bar Code transaction {trx_name} does not exist')
def step_non_existent_bar_code_transaction(context, trx_name):
    context.transactions[trx_name] = {'trxCode': 'DUMMY_NON_EXISTENT_TRX_CODE'}


@given('the end date of transaction {trx_name} by Bar Code is set to the past')
def step_set_bar_code_end_date_to_past(context, trx_name):
    end_date = datetime.datetime.now(ZoneInfo('Europe/Rome')) - datetime.timedelta(days=2)
    transaction = context.transactions[trx_name]
    response = patch_transaction_end_date(
        transaction_id=transaction['id'],
        initiative_id=context.initiative_id,
        user_id=transaction['userId'],
        new_end_date=end_date,
    )
    assert response.status_code == 204, (
        f'Barcode end date update failed: {response.status_code} {response.text}'
    )


@given('expired transaction statuses are updated for the initiative')
def step_update_expired_bar_code_transactions(context):
    response = post_update_expired_transactions_status(
        initiative_id=context.initiative_id
    )
    assert response.status_code == 200, (
        f'Expired transaction status update failed: {response.status_code} {response.text}'
    )


@then('the Bar Code authorization is rejected with error {error_code}')
@then('the Bar Code authorization is rejected with status {http_status:d} and error {error_code}')
@then('the Bar Code authorization is rejected with HTTP {http_status:d} and error {error_code}')
def step_check_bar_code_authorization_error(context, error_code, http_status=None):
    expected_status = http_status if http_status is not None else 404
    response = context.latest_merchant_authorization_bar_code
    assert response.status_code == expected_status, (
        f'Expected barcode authorization HTTP {expected_status}, got '
        f'{response.status_code} {response.text}'
    )
    assert response.json()['code'] == error_code, (
        f'Expected barcode authorization error {error_code}, got {response.text}'
    )


def get_point_of_sale_access_token(merchant_name, point_of_sale_name):
    client_credentials = secrets.merchants[f'merchant_{merchant_name}'].points_of_sale[
        point_of_sale_name
    ].client_credentials
    token_response = get_client_credentials_token(
        token_url=client_credentials.token_url,
        client_id=client_credentials.client_id,
        client_secret=client_credentials.client_secret,
        scope=client_credentials.get('scope')
    )

    assert token_response.status_code == 200, (
        f'POS token request failed: '
        f'{token_response.status_code} {token_response.text}'
    )
    access_token = token_response.json().get('access_token')
    assert access_token, 'POS token response does not contain an access_token'
    return access_token


@when("the point of sale {point_of_sale_name} of merchant {merchant_name} authorizes the transaction {trx_name} by Bar Code of amount {amount_cents} cents with default product GTIN")
@when('the point of sale {point_of_sale_name} of merchant {merchant_name} authorizes the transaction {trx_name} by Bar Code of amount {amount_cents} cents with product GTIN {product_gtin}')
def step_point_of_sale_authorize_bar_code(context, point_of_sale_name, merchant_name, trx_name, amount_cents,
                                          product_gtin=None):
    step_point_of_sale_try_to_authorize_bar_code(
        context=context,
        point_of_sale_name=point_of_sale_name,
        merchant_name=merchant_name,
        trx_name=trx_name,
        amount_cents=amount_cents,
        product_gtin=product_gtin
    )
    assert context.latest_merchant_authorization_bar_code.status_code == 200, (
        f'POS barcode authorization failed: '
        f'{context.latest_merchant_authorization_bar_code.status_code} '
        f'{context.latest_merchant_authorization_bar_code.text}'
    )


@when("the point of sale {point_of_sale_name} of merchant {merchant_name} tries to authorize the transaction {trx_name} by Bar Code of amount {amount_cents} cents with default product GTIN")
@when('the point of sale {point_of_sale_name} of merchant {merchant_name} tries to authorize the transaction {trx_name} by Bar Code of amount {amount_cents} cents with product GTIN {product_gtin}')
def step_point_of_sale_try_to_authorize_bar_code(context, point_of_sale_name, merchant_name, trx_name, amount_cents,
                                                 product_gtin=None):
    if product_gtin is None:
        product_gtin = context.product_gtin
    trx_code = context.transactions[trx_name]['trxCode']
    access_token = get_point_of_sale_access_token(
        merchant_name=merchant_name,
        point_of_sale_name=point_of_sale_name
    )

    context.latest_merchant_authorization_bar_code = put_authorize_bar_code_merchant(trx_code=trx_code,
                                                                                     initiative_id=context.initiative_id,
                                                                                     amount_cents=amount_cents,
                                                                                     access_token=access_token,
                                                                                     additional_properties={'productGtin': product_gtin})
    context.associated_merchant[trx_name] = merchant_name


@when("the point of sale {point_of_sale_name} of merchant {merchant_name} authorizes the transaction {trx_name} by Bar Code of amount {amount_cents} cents")
@when("the point of sale {point_of_sale_name} of merchant {merchant_name} authorizes the transaction {trx_name} by Bar Code of amount {amount_cents} cents without additional properties")
@when("the point of sale {point_of_sale_name} of merchant {merchant_name} authorizes the transaction {trx_name} by Bar Code of amount {amount_cents} cents without product GTIN")
def step_point_of_sale_authorize_bar_code_without_additional_properties(context, point_of_sale_name, merchant_name,
                                                                       trx_name, amount_cents):
    step_point_of_sale_try_to_authorize_bar_code_without_additional_properties(
        context=context,
        point_of_sale_name=point_of_sale_name,
        merchant_name=merchant_name,
        trx_name=trx_name,
        amount_cents=amount_cents
    )
    assert context.latest_merchant_authorization_bar_code.status_code == 200, (
        f'POS barcode authorization failed: '
        f'{context.latest_merchant_authorization_bar_code.status_code} '
        f'{context.latest_merchant_authorization_bar_code.text}'
    )


@when("the point of sale {point_of_sale_name} of merchant {merchant_name} tries to authorize the transaction {trx_name} by Bar Code of amount {amount_cents} cents")
@when("the point of sale {point_of_sale_name} of merchant {merchant_name} tries to authorize the transaction {trx_name} by Bar Code of amount {amount_cents} cents without additional properties")
@when("the point of sale {point_of_sale_name} of merchant {merchant_name} tries to authorize the transaction {trx_name} by Bar Code of amount {amount_cents} cents without product GTIN")
def step_point_of_sale_try_to_authorize_bar_code_without_additional_properties(context, point_of_sale_name,
                                                                               merchant_name, trx_name, amount_cents):
    trx_code = context.transactions[trx_name]['trxCode']
    access_token = get_point_of_sale_access_token(
        merchant_name=merchant_name,
        point_of_sale_name=point_of_sale_name
    )

    context.latest_merchant_authorization_bar_code = put_authorize_bar_code_merchant(
        trx_code=trx_code,
        initiative_id=context.initiative_id,
        amount_cents=amount_cents,
        access_token=access_token
    )
    context.associated_merchant[trx_name] = merchant_name



@when('the point of sale {point_of_sale_name} of merchant {merchant_name} tries to capture the transaction {trx_name} by Bar Code')
def step_point_of_sale_try_to_capture_bar_code(context, point_of_sale_name, merchant_name, trx_name):
    trx_code = context.transactions[trx_name]['trxCode']
    access_token = get_point_of_sale_access_token(
        merchant_name=merchant_name,
        point_of_sale_name=point_of_sale_name
    )

    context.latest_merchant_capture_bar_code = put_capture_bar_code_merchant(
        trx_code=trx_code,
        initiative_id=context.initiative_id,
        access_token=access_token
    )


@when('the point of sale {point_of_sale_name} of merchant {merchant_name} captures the transaction {trx_name} by Bar Code')
def step_point_of_sale_capture_bar_code(context, point_of_sale_name, merchant_name, trx_name):
    step_point_of_sale_try_to_capture_bar_code(
        context=context,
        point_of_sale_name=point_of_sale_name,
        merchant_name=merchant_name,
        trx_name=trx_name
    )

    assert context.latest_merchant_capture_bar_code.status_code == 200, (
        f'POS barcode capture failed: '
        f'{context.latest_merchant_capture_bar_code.status_code} '
        f'{context.latest_merchant_capture_bar_code.text}'
    )
    assert context.latest_merchant_capture_bar_code.json()['status'] == 'CAPTURED'


@when('the point of sale {point_of_sale_name} of merchant {merchant_name} requests cancellation of the transaction {trx_name} by Bar Code')
def step_point_of_sale_request_cancel_bar_code(context, point_of_sale_name, merchant_name, trx_name):
    access_token = get_point_of_sale_access_token(
        merchant_name=merchant_name,
        point_of_sale_name=point_of_sale_name
    )

    context.latest_cancellation_response = retry_bar_code_transaction_cancellation(
        initiative_id=context.initiative_id,
        transaction_id=context.transactions[trx_name]['id'],
        access_token=access_token
    )


@when('the point of sale {point_of_sale_name} of merchant {merchant_name} invoices the transaction {trx_name} by Bar Code')
def step_point_of_sale_invoice_bar_code(context, point_of_sale_name, merchant_name, trx_name):
    transaction_id = context.transactions[trx_name]['id']
    access_token = get_point_of_sale_access_token(
        merchant_name=merchant_name,
        point_of_sale_name=point_of_sale_name
    )

    context.latest_merchant_invoice_bar_code = post_invoice_bar_code_merchant(
        initiative_id=context.initiative_id,
        transaction_id=transaction_id,
        access_token=access_token,
        invoice_content=INVOICE_CONTENT,
        doc_number=INVOICE_DOC_NUMBER
    )

    assert context.latest_merchant_invoice_bar_code.status_code == 204, (
        f'POS barcode invoice failed: '
        f'{context.latest_merchant_invoice_bar_code.status_code} '
        f'{context.latest_merchant_invoice_bar_code.text}'
    )
    if not hasattr(context, 'transaction_pos_access_tokens'):
        context.transaction_pos_access_tokens = {}
    context.transaction_pos_access_tokens[trx_name] = access_token


@given("the citizen {citizen_name} fully performs the transaction {trx_name} by Bar Code at point of sale {point_of_sale_name} of merchant {merchant_name} of amount {amount_cents} cents with default product GTIN")
@given('the citizen {citizen_name} fully performs the transaction {trx_name} by Bar Code at point of sale {point_of_sale_name} of merchant {merchant_name} of amount {amount_cents} cents with product GTIN {product_gtin}')
def step_citizen_fully_performs_transaction_by_bar_code(context, citizen_name, trx_name, point_of_sale_name, merchant_name,
                                                        amount_cents, product_gtin=None):
    step_citizen_create_bar_code(context, citizen_name, trx_name)
    step_point_of_sale_authorize_bar_code(
        context, point_of_sale_name, merchant_name, trx_name, amount_cents, product_gtin
    )
    step_point_of_sale_capture_bar_code(context, point_of_sale_name, merchant_name, trx_name)
    step_point_of_sale_invoice_bar_code(context, point_of_sale_name, merchant_name, trx_name)


@when('the point of sale {point_of_sale_name} of merchant {merchant_name} reverses the transaction {trx_name} by Bar Code')
def step_point_of_sale_reversal_bar_code(context, point_of_sale_name, merchant_name, trx_name):
    transaction_id = context.transactions[trx_name]['id']
    access_token = get_point_of_sale_access_token(
        merchant_name=merchant_name,
        point_of_sale_name=point_of_sale_name
    )

    context.latest_merchant_reversal_bar_code = reverse_bar_code_transaction(
        initiative_id=context.initiative_id,
        transaction_id=transaction_id,
        access_token=access_token
    )
    context.transaction_pos_access_tokens[trx_name] = access_token


def reverse_bar_code_transaction(initiative_id, transaction_id, access_token):
    response = post_reversal_bar_code_merchant(
        initiative_id=initiative_id,
        transaction_id=transaction_id,
        access_token=access_token,
        reversal_content=REVERSAL_CONTENT,
        doc_number=REVERSAL_DOC_NUMBER
    )
    assert response.status_code == 204, (
        f'POS barcode reversal failed: {response.status_code} {response.text}'
    )
    return response


@when('the point of sale {point_of_sale_name} of merchant {merchant_name} tries to update the invoice of transaction {trx_name} by Bar Code')
def step_point_of_sale_try_update_invoice_bar_code(context, point_of_sale_name, merchant_name, trx_name):
    access_token = get_point_of_sale_access_token(
        merchant_name=merchant_name,
        point_of_sale_name=point_of_sale_name
    )
    context.latest_merchant_invoice_update_bar_code = post_invoice_bar_code_merchant(
        initiative_id=context.initiative_id,
        transaction_id=context.transactions[trx_name]['id'],
        access_token=access_token,
        invoice_content=UPDATED_INVOICE_CONTENT,
        doc_number=UPDATED_INVOICE_DOC_NUMBER,
        filename='updated-invoice.pdf'
    )
    if not hasattr(context, 'merchant_invoice_update_attempts_bar_code'):
        context.merchant_invoice_update_attempts_bar_code = {}
    context.merchant_invoice_update_attempts_bar_code.setdefault(
        trx_name, []
    ).append(context.latest_merchant_invoice_update_bar_code)
    context.transaction_pos_access_tokens[trx_name] = access_token


@when('the merchant {merchant_name} updates the invoice of transaction {trx_name} by Bar Code')
def step_merchant_update_invoice_bar_code(context, merchant_name, trx_name):
    expected_months = {
        datetime.datetime.now(ZoneInfo('Europe/Rome')).strftime('%Y-%m')
    }
    response = put_invoice_bar_code_as_merchant(
        initiative_id=context.initiative_id,
        transaction_id=context.transactions[trx_name]['id'],
        access_token=get_merchant_access_token(initiative_name=context.initiative_name, merchant_name=merchant_name),
        invoice_content=UPDATED_INVOICE_CONTENT,
        doc_number=UPDATED_INVOICE_DOC_NUMBER,
        filename='updated-invoice.pdf'
    )
    expected_months.add(
        datetime.datetime.now(ZoneInfo('Europe/Rome')).strftime('%Y-%m')
    )
    assert response.status_code == 204, (
        f'Merchant barcode invoice update failed: {response.status_code} {response.text}'
    )
    if not hasattr(context, 'invoice_update_months'):
        context.invoice_update_months = {}
    context.invoice_update_months[trx_name] = expected_months


@given('with Bar Code the transaction {trx_name} is {expected_status}')
@when('with Bar Code the transaction {trx_name} is {expected_status}')
@then('with Bar Code the transaction {trx_name} is {expected_status}')
def step_check_detail_transaction_bar_code(context, trx_name, expected_status):
    status = expected_status.upper()

    if status == 'CREATED':
        assert context.transactions[trx_name]['status'] == 'CREATED', (
            f"Expected transaction {trx_name} to be CREATED, "
            f"got {context.transactions[trx_name]['status']}"
        )
        return

    res = get_transaction_detail(
        context.transactions[trx_name]['id'],
        merchant_id=context.merchants[context.associated_merchant[trx_name]]['id']
    )

    if status in {'AUTHORIZED', 'CAPTURED', 'INVOICED', 'REFUNDED', 'REJECTED', 'REWARDED'}:
        assert res.status_code == 200, (
            f'Failed to get transaction {trx_name} details: '
            f'{res.status_code} {res.text}'
        )
        assert res.json()['status'] == status, (
            f'Expected transaction {trx_name} to be {status}, '
            f"got {res.json()['status']}"
        )
        return

    elif status == 'CANCELLED':
        assert context.latest_cancellation_response.status_code == 200, (
            f'POS barcode cancellation failed: '
            f'{context.latest_cancellation_response.status_code} '
            f'{context.latest_cancellation_response.text}'
        )
        assert res.status_code == 404, (
            f'Expected cancelled barcode transaction to be unavailable, '
            f'got {res.status_code} {res.text}'
        )
        return


@then('the capture has failed for {reason}')
def step_check_bar_code_capture_failed(context, reason):
    response = context.latest_merchant_capture_bar_code

    if reason == 'TRANSACTION ALREADY CAPTURED':
        assert response.status_code == 400, (
            f'Expected POS barcode capture to be rejected with HTTP 400, '
            f'got {response.status_code} {response.text}'
        )
        assert response.json().get('code') == 'PAYMENT_NOT_ALLOWED_FOR_TRX_STATUS', (
            f'Expected capture error code PAYMENT_NOT_ALLOWED_FOR_TRX_STATUS, '
            f'got {response.text}'
        )
    else:
        raise AssertionError(f'Unsupported capture failure reason: {reason}')


@then('the point of sale cancellation of transaction {trx_name} succeeds')
def step_check_point_of_sale_cancellation(context, trx_name):
    assert context.latest_cancellation_response.status_code == 200, (
        f'POS barcode cancellation failed: '
        f'{context.latest_cancellation_response.status_code} '
        f'{context.latest_cancellation_response.text}'
    )
    response = get_transaction_detail(
        context.transactions[trx_name]['id'],
        merchant_id=context.merchants[context.associated_merchant[trx_name]]['id']
    )
    assert response.status_code == 200, (
        f'Expected cancelled barcode transaction details, got '
        f'{response.status_code} {response.text}'
    )
    assert response.json()['status'] == 'CANCELLED'


@then('the point of sale cancellation is rejected because the transaction is captured')
def step_point_of_sale_cancellation_is_rejected_for_captured_transaction(context):
    response = context.latest_cancellation_response
    assert response.status_code == 400, (
        f'Expected POS barcode cancellation to be rejected, '
        f'got {response.status_code} {response.text}'
    )
    assert response.json()['code'] == 'PAYMENT_DELETE_NOT_ALLOWED_FOR_TRX_STATUS'

@then('with Bar Code the authorized transaction {trx_name} is CANCELLED')
def step_check_cancelled_authorized_transaction(context, trx_name):
    assert context.latest_cancellation_response.status_code == 200, (
        f'POS barcode cancellation failed: '
        f'{context.latest_cancellation_response.status_code} '
        f'{context.latest_cancellation_response.text}'
    )

    res = get_transaction_detail(
        context.transactions[trx_name]['id'],
        merchant_id=context.merchants[
            context.associated_merchant[trx_name]
        ]['id']
    )

    assert res.status_code == 200, (
        f'Failed to get cancelled transaction {trx_name}: '
        f'{res.status_code} {res.text}'
    )

    assert res.json()['status'] == 'CANCELLED', (
        f'Expected transaction {trx_name} to be CANCELLED, '
        f"got {res.json()['status']}"
    )