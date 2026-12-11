@transaction
@bar_code
@voucher_dinamico
Feature: Dynamic Bar Code voucher creation

  Background:
    Given the initiative is "voucher_dinamico"

  Scenario Outline: An enabled initiative issues a voucher for the requested amount
    Given the citizen A has fiscal code random
    And the citizen A tries to onboard the initiative
    And the onboard of A becomes OK within 300 seconds
    When the citizen A creates a Bar Code voucher X for <amount_euros> euros
    Then the Bar Code voucher X has amount <amount_cents> cents, wallet balance 4000 cents and duration 720 seconds
    And the wallet balance of A is 4000 cents

    Examples:
      | amount_euros | amount_cents |
      | 10           | 1000         |
      | 10,50        | 1050         |
