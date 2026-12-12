Feature: foundation

  Scenario: Tally runs show without an error
    Given tally is built from the code
    When it is run with show
    Then it exits without an error
