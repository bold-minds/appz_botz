Feature: Reading lists

  Scenario: An added book is counted
    Given Emma is on Summer Reads
    When you add Dune to Summer Reads
    Then Summer Reads holds 2 books
