Feature: Count a thing

  Scenario: 01-1
    Given "cup" has been counted once
    When someone runs tally add cup
    Then cup's count is 2, one more than before

  Scenario: 01-2
    Given "cup" has been counted three times and "tea" once
    When someone runs tally show
    Then it lists cup with 3 first, then tea with 1
