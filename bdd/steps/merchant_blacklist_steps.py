import os
from datetime import datetime, timezone

from behave import given, then, when

from api.idpay import (
    get_available_merchant_initiatives,
    get_enrolled_merchant_initiatives,
    put_merchant_initiative_onboarding,
)
from conf.configuration import settings


@given('the merchant blacklist fixtures are configured')
def merchant_blacklist_fixtures(context):
    assert settings.TARGET_ENV.lower() in {'dev', 'uat'}, 'Use a DEV or UAT test environment'
    keys = ('merchant_blacklist_initiative_id', 'merchant_blacklist_decoder_id',
            'merchant_blacklist_blocked_id', 'merchant_blacklist_control_id',
            'merchant_blacklist_ateco_denied_id')
    values = {key: context.config.userdata.get(key, '').strip() for key in keys}
    missing = [key for key, value in values.items() if not value]
    assert not missing, f'Missing Behave fixture options: {", ".join(missing)}'
    valore, decoder, blocked, control, ateco_denied = (values[key] for key in keys)
    assert valore != decoder, 'Use distinct test initiatives'
    assert len({blocked, control, ateco_denied}) == 3, 'Use three distinct test merchants'
    context.blacklist_initiatives = {'valore': valore, 'decoder': decoder}
    context.blacklist_merchants = {'blocked': blocked, 'control': control, 'ateco_denied': ateco_denied}


@given('the {role} merchant has an active Bonus Valore entry matching only "{identifier}"')
@when('the {role} merchant has an active Bonus Valore entry matching only "{identifier}"')
def add_temporary_blacklist_entry(context, role, identifier):
    uri = os.environ.get('PARI_MERCHANT_BLACKLIST_MONGO_URI')
    assert uri, 'Set PARI_MERCHANT_BLACKLIST_MONGO_URI for the test environment'
    from pymongo import MongoClient

    client = MongoClient(uri, serverSelectionTimeoutMS=5000)
    context.add_cleanup(client.close)
    payments = client['idpay-pagamenti']
    assert 'merchant_blacklist' in payments.list_collection_names(), 'Blacklist collection must already exist'
    merchant = payments.merchant.find_one(
        {'_id': context.blacklist_merchants[role]}, {'fiscalCode': 1, 'vatNumber': 1}
    )
    assert merchant, 'Fixture merchant not found'
    identifiers = {field: (merchant.get(field) or '').strip().upper()
                   for field in ('fiscalCode', 'vatNumber')}
    assert all(identifiers.values()), 'Use a fixture with both CF and VAT number'
    assert identifier in identifiers
    initiative_id = context.blacklist_initiatives['valore']
    entries = payments.merchant_blacklist
    assert entries.find_one({
        'initiativeId': initiative_id, 'enabled': True,
        '$or': [{field: value} for field, value in identifiers.items()],
    }, {'_id': 1}) is None, 'Remove or disable pre-existing matching test entries'

    other = next(field for field in identifiers if field != identifier)
    mismatch = '99999999999' if identifiers[other] != '99999999999' else '88888888888'
    identifiers[other] = mismatch
    now = datetime.now(timezone.utc)
    result = entries.insert_one({
        '_id': f"{initiative_id}_{identifiers['fiscalCode']}_{identifiers['vatNumber']}",
        'initiativeId': initiative_id,
        **identifiers,
        'enabled': True,
        'createdAt': now,
        'updatedAt': now,
    })
    context.add_cleanup(entries.delete_one, {'_id': result.inserted_id, 'createdAt': now})


@when('the {role} merchant lists available initiatives for "{initiative}"')
def list_merchant_initiatives(context, role, initiative):
    initiative_id = context.blacklist_initiatives[initiative]
    page = 0
    context.blacklist_initiative = None
    while True:
        response = get_available_merchant_initiatives(context.blacklist_merchants[role], page=page)
        assert response.status_code == 200, f'Available initiatives returned HTTP {response.status_code}'
        payload = response.json()
        assert payload['size'] > 0, 'Available initiatives returned an invalid page size'
        context.blacklist_initiative = next(
            (item for item in payload['content'] if item['initiativeId'] == initiative_id), None
        )
        if context.blacklist_initiative is not None or (page + 1) * payload['size'] >= payload['totalElements']:
            return
        page += 1


@then('the initiative is returned with onboard status "{status}" and blacklisted "{blacklisted}"')
def assert_merchant_blacklist_status(context, status, blacklisted):
    initiative = context.blacklist_initiative
    assert initiative is not None, 'Test initiative is missing from available initiatives'
    assert initiative.get('onboardStatus') == status
    assert initiative.get('blacklisted') is (blacklisted == 'true')


@when('the {role} merchant requests enrollment in "{initiative}"')
def request_enrollment(context, role, initiative):
    context.blacklist_enrollment_response = put_merchant_initiative_onboarding(
        context.blacklist_merchants[role], context.blacklist_initiatives[initiative]
    )


@then('enrollment is rejected by the merchant blacklist')
def assert_blacklist_enrollment_rejected(context):
    response = context.blacklist_enrollment_response
    assert response.status_code == 403, f'Enrollment returned HTTP {response.status_code}, expected 403'
    assert response.json().get('code') == 'MERCHANT_ADHESION_NOT_ALLOWED_BLACKLIST'


@then('enrollment succeeds')
def assert_enrollment_succeeded(context):
    response = context.blacklist_enrollment_response
    assert response.status_code == 200, f'Enrollment returned HTTP {response.status_code}, expected 200'
    assert response.json().get('status') == 'ONBOARDING_OK'


def is_enrolled(context, role, initiative):
    response = get_enrolled_merchant_initiatives(context.blacklist_merchants[role])
    assert response.status_code == 200, f'Enrolled initiatives returned HTTP {response.status_code}'
    return any(item['initiativeId'] == context.blacklist_initiatives[initiative] for item in response.json())


@then('the {role} merchant is enrolled in "{initiative}"')
def assert_enrolled(context, role, initiative):
    assert is_enrolled(context, role, initiative), 'Expected to find the initiative among enrollments'


@then('the {role} merchant is not enrolled in "{initiative}"')
def assert_not_enrolled(context, role, initiative):
    assert not is_enrolled(context, role, initiative), 'Rejected enrollment was saved'
