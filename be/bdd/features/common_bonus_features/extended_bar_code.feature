@bonus_elettrodomestici
@bonus_decoder
@transaction
@bar_code
Feature: Long-lived barcode created after onboarding: cancellation and trxCode reuse

  Background:
    Given the initiative is active
    And the citizen A is 21 years old exactly
    And the citizen A has ISEE 24000 of type "ordinario"
    And the citizen A selects ISEE type "under_25000"
    And the citizen A tries to onboard the initiative
    And the onboard of A becomes OK within 300 seconds
    And the merchant 1 is qualified

  Scenario: An onboarded citizen has an automatically created long-lived barcode
    When the citizen A retrieves the active Bar Code transaction AUTO
    Then the Bar Code transaction AUTO is an automatically created long-lived barcode

  Scenario: A point of sale cancels an authorized long-lived barcode and the same code is authorized again
    Given the citizen A retrieves the active Bar Code transaction AUTO
    When the point of sale pos_1 of merchant 1 tries to authorize the transaction AUTO by Bar Code of amount 20000 cents with default product GTIN
    Then with Bar Code the transaction AUTO is authorized
    When the point of sale pos_1 of merchant 1 requests cancellation of the transaction AUTO by Bar Code
    Then the point of sale cancellation of transaction AUTO succeeds
    And the citizen A has a replacement long-lived Bar Code transaction REPLACEMENT reusing the trxCode of AUTO
    When the point of sale pos_1 of merchant 1 tries to authorize the transaction REPLACEMENT by Bar Code of amount 20000 cents with default product GTIN
    Then with Bar Code the transaction REPLACEMENT is authorized

  Scenario: A point of sale cannot cancel an already cancelled long-lived barcode
    Given the citizen A retrieves the active Bar Code transaction AUTO
    When the point of sale pos_1 of merchant 1 tries to authorize the transaction AUTO by Bar Code of amount 20000 cents with default product GTIN
    Then with Bar Code the transaction AUTO is authorized
    When the point of sale pos_1 of merchant 1 requests cancellation of the transaction AUTO by Bar Code
    Then the point of sale cancellation of transaction AUTO succeeds
    When the point of sale pos_1 of merchant 1 requests cancellation of the transaction AUTO by Bar Code
    Then the point of sale cancellation of transaction AUTO is rejected with HTTP 400 and error PAYMENT_DELETE_NOT_ALLOWED_FOR_TRX_STATUS

  Scenario: A point of sale cannot cancel a long-lived barcode that was not authorized
    Given the citizen A retrieves the active Bar Code transaction AUTO
    When the point of sale pos_1 of merchant 1 requests cancellation of the transaction AUTO by Bar Code
    Then the point of sale cancellation of transaction AUTO is rejected with HTTP 403 and error PAYMENT_NOT_ALLOWED_MISMATCHED_MERCHANT
