@merchant_blacklist
Feature: Merchant blacklist for initiative enrollment

  Scenario Outline: One matching identifier is enough to deny enrollment
    Given the merchant blacklist fixtures are configured
    And the blocked merchant has an active Bonus Valore entry matching only "<identifier>"
    When the blocked merchant lists available initiatives for "valore"
    Then the initiative is returned with onboard status "NOT_ONBOARDABLE" and blacklisted "true"
    When the blocked merchant requests enrollment in "valore"
    Then enrollment is rejected by the merchant blacklist
    And the blocked merchant is not enrolled in "valore"

    Examples:
      | identifier |
      | fiscalCode |
      | vatNumber  |

//da cancellare, dipende dal db
  Scenario: An eligible merchant enrolls and retains the enrollment when blacklisted later
    Given the merchant blacklist fixtures are configured
    When the control merchant lists available initiatives for "valore"
    Then the initiative is returned with onboard status "ONBOARDABLE" and blacklisted "false"
    When the control merchant requests enrollment in "valore"
    Then enrollment succeeds
    And the control merchant is enrolled in "valore"
    When the control merchant has an active Bonus Valore entry matching only "fiscalCode"
    Then the control merchant is enrolled in "valore"

  Scenario: A Bonus Valore blacklist entry does not block enrollment in Bonus Decoder
    Given the merchant blacklist fixtures are configured
    And the blocked merchant has an active Bonus Valore entry matching only "fiscalCode"
    When the blocked merchant lists available initiatives for "decoder"
    Then the initiative is returned with onboard status "ONBOARDABLE" and blacklisted "false"
    When the blocked merchant requests enrollment in "decoder"
    Then enrollment succeeds
    And the blocked merchant is enrolled in "decoder"

  Scenario: An ATECO mismatch alone is not a blacklist match
    Given the merchant blacklist fixtures are configured
    When the ateco_denied merchant lists available initiatives for "valore"
    Then the initiative is returned with onboard status "NOT_ONBOARDABLE" and blacklisted "false"
