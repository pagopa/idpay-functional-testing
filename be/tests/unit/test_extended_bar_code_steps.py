"""Offline checks for the long-lived barcode lifecycle steps."""
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from bdd.steps import bar_code_steps

FISCAL_CODE = 'RSSMRA80A01H501U'
INITIATIVE_ID = 'initiative'
TRX_END_DATE = '2027-01-07T23:59:59+01:00'
GRANT_CENTS = 7000
LONG_LIVED_SECONDS = 15 * 24 * 60 * 60


def make_context(**transactions):
    return SimpleNamespace(
        citizens_fc={'A': FISCAL_CODE},
        initiative_id=INITIATIVE_ID,
        transactions=dict(transactions),
        associated_citizen={name: FISCAL_CODE for name in transactions},
    )


def make_response(status_code, body=None):
    response = Mock()
    response.status_code = status_code
    response.json.return_value = body if body is not None else {}
    response.text = str(body)
    return response


def auto_created_transaction(**overrides):
    transaction = {
        'id': 'AUTO_ID',
        'trxCode': 'AUTO_CODE',
        'status': 'CREATED',
        'trxDate': '2026-12-23T10:00:00+01:00',
        'voucherAmountCents': GRANT_CENTS,
        'trxEndDate': TRX_END_DATE,
        'trxExpirationSeconds': LONG_LIVED_SECONDS,
    }
    transaction.update(overrides)
    return transaction


class RetrieveActiveBarCodeTest(unittest.TestCase):
    def test_polls_until_the_active_barcode_exists(self):
        context = make_context()
        transaction = auto_created_transaction()
        with patch.object(bar_code_steps, 'tokenize_fc', return_value='TOKEN'), \
             patch.object(bar_code_steps, 'get_retrieve_payment_bar_code',
                          side_effect=[make_response(404), make_response(200, transaction)]) as retrieve, \
             patch.object(bar_code_steps.time, 'sleep') as sleep:
            bar_code_steps.step_citizen_retrieve_active_bar_code(context, 'A', 'AUTO')
        self.assertEqual(retrieve.call_count, 2)
        sleep.assert_called_once_with(2)
        self.assertEqual(context.transactions['AUTO']['userId'], 'TOKEN')
        self.assertEqual(context.associated_citizen['AUTO'], FISCAL_CODE)

    def test_fails_when_no_active_barcode_exists(self):
        context = make_context()
        with patch.object(bar_code_steps, 'tokenize_fc', return_value='TOKEN'), \
             patch.object(bar_code_steps, 'get_retrieve_payment_bar_code',
                          return_value=make_response(404, {'code': 'NOT_FOUND'})), \
             patch.object(bar_code_steps.time, 'sleep'):
            with self.assertRaises(AssertionError):
                bar_code_steps.step_citizen_retrieve_active_bar_code(context, 'A', 'AUTO')
        self.assertEqual(context.transactions, {})


class AutoCreatedLongLivedBarCodeTest(unittest.TestCase):
    def test_accepts_a_created_long_lived_barcode_matching_the_wallet_grant(self):
        context = make_context(AUTO=auto_created_transaction())
        with patch.object(bar_code_steps, 'get_io_token', return_value='TOKEN'), \
             patch.object(bar_code_steps, 'wallet',
                          return_value=make_response(200, {'amountCents': GRANT_CENTS})):
            bar_code_steps.step_check_auto_created_long_lived_bar_code(context, 'AUTO')

    def test_rejects_unexpected_status_amount_expiry_or_wallet_mismatch(self):
        variants = (
            auto_created_transaction(status='CAPTURED'),
            auto_created_transaction(voucherAmountCents=0),
            auto_created_transaction(trxExpirationSeconds=12 * 60),
        )
        for transaction in variants:
            with self.subTest(transaction=transaction):
                context = make_context(AUTO=transaction)
                with patch.object(bar_code_steps, 'get_io_token', return_value='TOKEN'), \
                     patch.object(bar_code_steps, 'wallet',
                                  return_value=make_response(200, {'amountCents': GRANT_CENTS})):
                    with self.assertRaises(AssertionError):
                        bar_code_steps.step_check_auto_created_long_lived_bar_code(context, 'AUTO')

        context = make_context(AUTO=auto_created_transaction())
        with patch.object(bar_code_steps, 'get_io_token', return_value='TOKEN'), \
             patch.object(bar_code_steps, 'wallet',
                          return_value=make_response(200, {'amountCents': GRANT_CENTS - 1})):
            with self.assertRaises(AssertionError):
                bar_code_steps.step_check_auto_created_long_lived_bar_code(context, 'AUTO')


class ReplacementLongLivedBarCodeTest(unittest.TestCase):
    def replacement(self, **overrides):
        transaction = auto_created_transaction(
            id='REPLACEMENT_ID', voucherAmountCents=GRANT_CENTS, trxEndDate=TRX_END_DATE)
        transaction.update(overrides)
        return transaction

    def test_accepts_a_new_transaction_reusing_the_original_code(self):
        context = make_context(AUTO=auto_created_transaction())
        with patch.object(bar_code_steps, 'tokenize_fc', return_value='TOKEN'), \
             patch.object(bar_code_steps, 'get_retrieve_payment_bar_code',
                          return_value=make_response(200, self.replacement())):
            bar_code_steps.step_check_replacement_long_lived_bar_code(
                context, 'A', 'REPLACEMENT', 'AUTO')
        self.assertEqual(context.transactions['REPLACEMENT']['id'], 'REPLACEMENT_ID')

    def test_rejects_replacements_that_do_not_preserve_the_original_barcode(self):
        variants = (
            self.replacement(id='AUTO_ID'),
            self.replacement(trxCode='OTHER_CODE'),
            self.replacement(trxDate='2026-12-24T10:00:00+01:00'),
            self.replacement(status='CANCELLED'),
            self.replacement(voucherAmountCents=GRANT_CENTS - 1),
            self.replacement(trxEndDate='2027-02-07T23:59:59+01:00'),
        )
        for transaction in variants:
            with self.subTest(transaction=transaction):
                context = make_context(AUTO=auto_created_transaction())
                with patch.object(bar_code_steps, 'tokenize_fc', return_value='TOKEN'), \
                     patch.object(bar_code_steps, 'get_retrieve_payment_bar_code',
                                  return_value=make_response(200, transaction)):
                    with self.assertRaises(AssertionError):
                        bar_code_steps.step_check_replacement_long_lived_bar_code(
                            context, 'A', 'REPLACEMENT', 'AUTO')


class CancellationRejectionTest(unittest.TestCase):
    def test_accepts_the_expected_status_and_error_code(self):
        context = SimpleNamespace(latest_cancellation_response=make_response(
            400, {'code': 'PAYMENT_DELETE_NOT_ALLOWED_FOR_TRX_STATUS'}))
        bar_code_steps.step_check_cancellation_rejected(
            context, 'AUTO', 400, 'PAYMENT_DELETE_NOT_ALLOWED_FOR_TRX_STATUS')

    def test_rejects_unexpected_status_or_error_code(self):
        for status_code, body in (
            (200, {'code': 'PAYMENT_DELETE_NOT_ALLOWED_FOR_TRX_STATUS'}),
            (400, {'code': 'OTHER_ERROR'}),
        ):
            with self.subTest(status_code=status_code, body=body):
                context = SimpleNamespace(latest_cancellation_response=make_response(status_code, body))
                with self.assertRaises(AssertionError):
                    bar_code_steps.step_check_cancellation_rejected(
                        context, 'AUTO', 400, 'PAYMENT_DELETE_NOT_ALLOWED_FOR_TRX_STATUS')


if __name__ == '__main__':
    unittest.main()
