@transaction
@bar_code
@wallet_balance
Feature: Wallet balance after barcode authorization

  Background:
    Given the initiative is active

  Scenario Outline: An authorized barcode payment leaves the expected wallet balance
    Given the citizen A is 21 years old exactly
    And the citizen A has ISEE 24000 of type "ordinario"
    And the citizen A selects ISEE type "under_25000"
    And the citizen A tries to onboard the initiative
    And the onboard of A becomes OK within 300 seconds
    And the merchant 1 is qualified
    And the citizen A creates the extended Bar Code transaction X for 5000 cents
    When the point of sale pos_1 of merchant 1 authorizes the transaction X by Bar Code of amount 20000 cents with default product GTIN
    Then the wallet balance of A is <balance_cents> cents

    @bonus_decoder
    Examples: Bonus Decoder
      | balance_cents |
      | 4000          |

    @bonus_elettrodomestici
    Examples: Bonus Elettrodomestici
      | balance_cents |
      | 15000         |

  @family
  Scenario Outline: An authorized barcode payment leaves the expected family wallet balance
    Given citizens A B C have fiscal code random
    And citizens A B C are in the same family
    And citizens A B C have ISEE 19999 of type "ordinario"
    And the citizen A selects ISEE type "under_25000"
    And the citizen A tries to onboard the initiative
    And the onboard of A becomes OK within 300 seconds
    And the citizen B tries to onboard the initiative
    And the citizen C tries to onboard the initiative
    And the onboards of B C are family joined
    And the merchant 1 is qualified
    And the citizen A creates the extended Bar Code transaction X for 5000 cents
    When the point of sale pos_1 of merchant 1 authorizes the transaction X by Bar Code of amount 20000 cents with default product GTIN
    Then the wallet balance of A is <balance_cents> cents

    @bonus_decoder
    Examples: Bonus Decoder
      | balance_cents |
      | 4000          |

    @bonus_elettrodomestici
    Examples: Bonus Elettrodomestici
      | balance_cents |
      | 15000         |
