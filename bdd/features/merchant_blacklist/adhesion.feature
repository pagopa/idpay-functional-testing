@merchant_blacklist
Feature: Blacklist status in available merchant initiatives

  Scenario: Available initiatives expose a consistent blacklist status
    Given a test merchant is configured
    When the merchant lists available initiatives
    Then each initiative exposes a boolean blacklist status
    And every blacklisted initiative is not onboardable
