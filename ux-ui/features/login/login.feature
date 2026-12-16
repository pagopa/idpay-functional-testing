@organization_portal @merchant_portal @rdb @user_portal
@login
Feature: Login to the portals

  @demo
  Scenario: A user logs in to the portal with SPID and lands on the reserved area
    When the user logs in to the portal with SPID
    Then the user sees the reserved area of the portal

  Scenario: A logged in user opens the reserved area without logging in again
    Given the user is logged in to the portal
    When the user opens the reserved area of the portal
    Then the user sees the reserved area of the portal
