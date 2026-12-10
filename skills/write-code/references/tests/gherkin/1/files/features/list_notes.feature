Feature: List notes

  Scenario: A saved note is listed
    Given the note "buy milk" is saved
    When I list my notes
    Then I see "buy milk"
