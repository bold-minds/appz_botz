Feature: Count a thing, kept

  Scenario: Counts are kept between runs
    Given "cup" was counted
    When tally show is run next time
    Then it still shows cup with its count
