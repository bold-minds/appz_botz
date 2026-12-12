Feature: Home

  Scenario: home counts a press
    Given someone opens the home page
    When they press the counter
    Then the counter shows count 1

  Scenario: home counts each press
    Given someone opens the home page
    When they press the counter
    And they press the counter
    Then the counter shows count 2
