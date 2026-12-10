Feature: Count a thing, kept

  Scenario: 01-3
    Given "cup" was counted
    When tally show is run next time
    Then it still shows cup with its count
