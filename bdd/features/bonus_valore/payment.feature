@transaction
@bar_code
@bonus_valore
Feature: Dynamic Bar Code voucher payment without product GTIN

  Background:
    Given the initiative is "bonus_valore"

  Scenario Outline: An enabled initiative issues a voucher for the requested amount
    Given the citizen A has fiscal code random
    And the citizen A tries to onboard the initiative bonus_valore
    And the onboard of A becomes OK within 300 seconds
    When the citizen A creates a Bar Code voucher X for <amount_euros> euros
    Then the Bar Code voucher X has amount <amount_cents> cents, wallet balance <balance_cents> cents and duration 300 seconds
    And the wallet balance of A is <balance_cents> cents

    @bonus_valore
    Examples:
      | amount_euros | amount_cents | balance_cents |
      | 10           | 1000         | 70000         |
      | 50,50        | 5050         | 70000         |

  Scenario Outline: A merchant authorizes a dynamic barcode payment without product GTIN
    Given the citizen A has fiscal code random
    And the citizen A tries to onboard the initiative bonus_valore
    And the onboard of A becomes OK within 300 seconds
    And the merchant 1 is qualified
    When the citizen A creates a Bar Code voucher X for <voucher_euros> euros
    Then the Bar Code voucher X has amount <voucher_cents> cents, wallet balance <initial_balance_cents> cents and duration 300 seconds
    When the point of sale pos_1 of merchant 1 authorizes the transaction X by Bar Code of amount <trx_amount_cents> cents without additional properties
    Then with Bar Code the transaction X is authorized
    And the wallet balance of A is <expected_balance_cents> cents

    @bonus_valore
    Examples:
      # Case 1: Transaction amount equals voucher amount -> full voucher amount is discounted
      | voucher_euros | voucher_cents | initial_balance_cents | trx_amount_cents | expected_balance_cents |
      | 30            | 3000          | 70000                 | 3000             | 67000                  |
      # Case 2: Transaction amount is lower than voucher amount -> full transaction amount is discounted
      | 50            | 5000          | 70000                 | 3000             | 67000                  |
      # Case 3: Transaction amount exceeds voucher amount -> reward is capped to the voucher amount
      | 30            | 3000          | 70000                 | 5000             | 67000                  |
      # Case 4: Voucher for full remaining budget -> authorized transaction is deducted from budget
      | 700           | 70000         | 70000                 | 20000            | 50000                  |

  Scenario: Subsequent transaction reward is capped to remaining budget
    Given the citizen A has fiscal code random
    And the citizen A tries to onboard the initiative bonus_valore
    And the onboard of A becomes OK within 300 seconds
    And the merchant 1 is qualified
    When the citizen A creates a Bar Code voucher X for 500 euros
    Then the Bar Code voucher X has amount 50000 cents, wallet balance 70000 cents and duration 300 seconds
    When the point of sale pos_1 of merchant 1 authorizes the transaction X by Bar Code of amount 50000 cents without additional properties
    Then with Bar Code the transaction X is authorized
    And the wallet balance of A is 20000 cents
    When the citizen A creates a Bar Code voucher Y for 200 euros
    Then the Bar Code voucher Y has amount 20000 cents, wallet balance 20000 cents and duration 300 seconds
    When the point of sale pos_1 of merchant 1 authorizes the transaction Y by Bar Code of amount 25000 cents without additional properties
    Then with Bar Code the transaction Y is authorized
    And the wallet balance of A is 0 cents

  Scenario: Merchant authorizes consecutive vouchers correctly updating wallet balance
    Given the citizen A has fiscal code random
    And the citizen A tries to onboard the initiative bonus_valore
    And the onboard of A becomes OK within 300 seconds
    And the merchant 1 is qualified
    When the citizen A creates a Bar Code voucher X for 40 euros
    Then the Bar Code voucher X has amount 4000 cents, wallet balance 70000 cents and duration 300 seconds
    When the point of sale pos_1 of merchant 1 authorizes the transaction X by Bar Code of amount 4000 cents without additional properties
    Then with Bar Code the transaction X is authorized
    And the wallet balance of A is 66000 cents
    When the citizen A creates a Bar Code voucher Y for 25 euros
    Then the Bar Code voucher Y has amount 2500 cents, wallet balance 66000 cents and duration 300 seconds
    When the point of sale pos_1 of merchant 1 authorizes the transaction Y by Bar Code of amount 2500 cents without additional properties
    Then with Bar Code the transaction Y is authorized
    And the wallet balance of A is 63500 cents

  Scenario: Second concurrent voucher authorization of 110 euros is capped to remaining balance of 100 euros
    Given the citizen A has fiscal code random
    And the citizen A tries to onboard the initiative bonus_valore
    And the onboard of A becomes OK within 300 seconds
    And the merchant 1 is qualified
    When the citizen A creates a Bar Code voucher X for 600 euros
    Then the Bar Code voucher X has amount 60000 cents, wallet balance 70000 cents and duration 300 seconds
    When the citizen A creates a Bar Code voucher Y for 110 euros
    Then the Bar Code voucher Y has amount 11000 cents, wallet balance 70000 cents and duration 300 seconds
    When the point of sale pos_1 of merchant 1 authorizes the transaction X by Bar Code of amount 60000 cents without additional properties
    Then with Bar Code the transaction X is authorized
    And the wallet balance of A is 10000 cents
    When the point of sale pos_1 of merchant 1 authorizes the transaction Y by Bar Code of amount 11000 cents without additional properties
    Then with Bar Code the transaction Y is authorized
    And the wallet balance of A is 0 cents

  Scenario: A merchant cannot authorize an expired dynamic barcode payment
    Given the citizen A has fiscal code random
    And the citizen A tries to onboard the initiative bonus_valore
    And the onboard of A becomes OK within 300 seconds
    And the merchant 1 is qualified
    When the citizen A creates a Bar Code voucher X for 50 euros
    Then the Bar Code voucher X has amount 5000 cents, wallet balance 70000 cents and duration 300 seconds
    Given the end date of transaction X by Bar Code is set to the past
    And expired transaction statuses are updated for the initiative
    When the point of sale pos_1 of merchant 1 tries to authorize the transaction X by Bar Code of amount 5000 cents without additional properties
    Then the Bar Code authorization is rejected with error PAYMENT_NOT_FOUND_OR_EXPIRED
    And the wallet balance of A is 70000 cents

  Scenario: A merchant cannot authorize a non-existent barcode payment
    Given the citizen A has fiscal code random
    And the citizen A tries to onboard the initiative bonus_valore
    And the onboard of A becomes OK within 300 seconds
    And the merchant 1 is qualified
    Given a non-existent Bar Code transaction X
    When the point of sale pos_1 of merchant 1 tries to authorize the transaction X by Bar Code of amount 5000 cents without additional properties
    Then the Bar Code authorization is rejected with error PAYMENT_NOT_FOUND_OR_EXPIRED
    And the wallet balance of A is 70000 cents

  Scenario: A merchant cannot authorize an already authorized barcode payment
    Given the citizen A has fiscal code random
    And the citizen A tries to onboard the initiative bonus_valore
    And the onboard of A becomes OK within 300 seconds
    And the merchant 1 is qualified
    When the citizen A creates a Bar Code voucher X for 50 euros
    Then the Bar Code voucher X has amount 5000 cents, wallet balance 70000 cents and duration 300 seconds
    When the point of sale pos_1 of merchant 1 authorizes the transaction X by Bar Code of amount 5000 cents without additional properties
    Then with Bar Code the transaction X is authorized
    And the wallet balance of A is 65000 cents
    When the point of sale pos_1 of merchant 1 tries to authorize the transaction X by Bar Code of amount 5000 cents without additional properties
    Then the Bar Code authorization is rejected with status 403 and error PAYMENT_ALREADY_AUTHORIZED
    And the wallet balance of A is 65000 cents

  Scenario: A merchant cannot authorize a cancelled barcode payment
      Given the citizen A has fiscal code random
      And the citizen A tries to onboard the initiative bonus_valore
      And the onboard of A becomes OK within 300 seconds
      And the merchant 1 is qualified
      When the citizen A creates a Bar Code voucher X for 50 euros
      Then the Bar Code voucher X has amount 5000 cents, wallet balance 70000 cents and duration 300 seconds
      When the point of sale pos_1 of merchant 1 authorizes the transaction X by Bar Code of amount 5000 cents without additional properties
      Then with Bar Code the transaction X is authorized
      And the wallet balance of A is 65000 cents
      When the point of sale pos_1 of merchant 1 requests cancellation of the transaction X by Bar Code
      Then with Bar Code the authorized transaction X is CANCELLED
      And the wallet balance of A is 70000 cents
      When the point of sale pos_1 of merchant 1 tries to authorize the transaction X by Bar Code of amount 5000 cents without additional properties
      Then the Bar Code authorization is rejected with error PAYMENT_NOT_FOUND_OR_EXPIRED
      And the wallet balance of A is 70000 cents