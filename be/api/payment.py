import datetime

import requests

from conf.configuration import secrets
from conf.configuration import settings


def post_create_extended_payment_bar_code(initiative_id: str, user_id: str, voucher_amount_cents: int):
    payment = settings.IDPAY.endpoints.payment
    return requests.post(
        f'{secrets.base_path.IDPAY.internal.rstrip("/")}{payment.internal_path}'
        f'{payment.path}{payment.bar_code.path}/extended',
        headers={'x-user-id': user_id},
        json={'initiativeId': initiative_id, 'voucherAmountCents': voucher_amount_cents},
        timeout=settings.default_timeout,
    )


def get_retrieve_payment_bar_code(initiative_id: str, user_id: str, api_version: str | None = None,
                                  mode: str | None = None):
    """Retrieve the active barcode of a user for an initiative."""
    payment = settings.IDPAY.endpoints.payment
    headers = {'x-user-id': user_id}
    if api_version is not None:
        headers['X-API-Version'] = api_version
    params = {'mode': mode} if mode is not None else None
    return requests.get(
        f'{secrets.base_path.IDPAY.internal.rstrip("/")}{payment.internal_path}'
        f'{payment.path}/initiatives/{initiative_id}{payment.bar_code.path}',
        headers=headers,
        params=params,
        timeout=settings.default_timeout,
    )


def patch_transaction_end_date(
        transaction_id: str,
        initiative_id: str,
        user_id: str,
        new_end_date: datetime.datetime):
    """Update a transaction end date using an offset-aware datetime."""
    if new_end_date.utcoffset() is None:
        raise ValueError('new_end_date must include a timezone offset')

    payment = settings.IDPAY.endpoints.payment
    return requests.patch(
        f'{secrets.base_path.IDPAY.internal.rstrip("/")}{payment.internal_path}'
        f'{payment.transaction_end_date_test_support.format(transaction_id=transaction_id)}',
        params={
            'initiativeId': initiative_id,
            'userId': user_id,
            'newEndDate': new_end_date.isoformat(),
        },
        timeout=settings.default_timeout,
    )


def post_update_expired_transactions_status(initiative_id: str):
    """Process expired transactions and return the raw response with counters."""
    payment = settings.IDPAY.endpoints.payment
    return requests.post(
        f'{secrets.base_path.IDPAY.internal.rstrip("/")}{payment.internal_path}'
        f'{payment.expired_transactions_update_status.format(initiative_id=initiative_id)}',
        timeout=settings.default_timeout,
    )
