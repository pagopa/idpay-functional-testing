from behave import given, then, when

from api.idpay import get_available_merchant_initiatives
from conf.configuration import settings


@given('a test merchant is configured')
def merchant_is_configured(context):
    assert settings.TARGET_ENV.lower() in {'dev', 'uat'}, 'Use a DEV or UAT test environment'
    context.blacklist_merchant_id = context.config.userdata.get('merchant_blacklist_merchant_id', '').strip()
    assert context.blacklist_merchant_id, 'Set -D merchant_blacklist_merchant_id to an existing test merchant'


@when('the merchant lists available initiatives')
def list_merchant_initiatives(context):
    response = get_available_merchant_initiatives(context.blacklist_merchant_id)
    assert response.status_code == 200, f'Available initiatives returned HTTP {response.status_code}'
    context.blacklist_initiatives = response.json()['content']
    assert isinstance(context.blacklist_initiatives, list), 'Expected a list in content'


@then('each initiative exposes a boolean blacklist status')
def assert_merchant_blacklist_status(context):
    for initiative in context.blacklist_initiatives:
        assert isinstance(initiative.get('blacklisted'), bool), (
            f"Initiative {initiative.get('initiativeId')} must expose boolean blacklisted"
        )


@then('every blacklisted initiative is not onboardable')
def assert_blacklisted_initiatives_are_not_onboardable(context):
    for initiative in context.blacklist_initiatives:
        if initiative['blacklisted']:
            assert initiative.get('onboardStatus') == 'NOT_ONBOARDABLE', (
                f"Blacklisted initiative {initiative.get('initiativeId')} must be NOT_ONBOARDABLE"
            )
