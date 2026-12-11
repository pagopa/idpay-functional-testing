@transaction
@bar_code
@voucher_dinamico
Feature: Dynamic Bar Code voucher creation

  Background:
    Given the initiative is "voucher_dinamico"
    And the citizen A has fiscal code random
    And the citizen A tries to onboard the initiative
    And the onboard of A becomes OK within 300 seconds

  Scenario Outline: An enabled initiative issues a voucher for the requested amount
    When the citizen A creates a Bar Code voucher X for <amount_euros> euros
    Then the Bar Code voucher X has amount <amount_cents> cents, wallet balance 4000 cents and duration 720 seconds
    And the wallet balance of A is 4000 cents

    Examples:
      | amount_euros | amount_cents |
      | 10           | 1000         |
      | 10,50        | 1050         |

  Scenario Outline: A standard voucher without a requested amount uses the initiative duration
    When the citizen A creates the transaction X by Bar Code with API version <api_version>
    Then the Bar Code voucher X has amount 4000 cents, wallet balance 4000 cents and duration 720 seconds
    And the wallet balance of A is 4000 cents

    Examples:
      | api_version |
      | v1          |
      | v2          |
