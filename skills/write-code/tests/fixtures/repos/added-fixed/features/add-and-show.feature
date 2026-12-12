Feature: Count a thing

  Scenario: Adding a thing counts one more of it
    Given "cup" has been counted once
    When someone runs tally add cup
    Then cup's count is 2, one more than before

  Scenario: Show lists the most counted first
    Given "cup" has been counted three times and "tea" once
    When someone runs tally show
    Then it lists cup with 3 first, then tea with 1
