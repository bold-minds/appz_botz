Feature: Theme

  Scenario: Pick the dark theme
    Given I open the settings
    When I pick the "dark" theme
    Then the page turns dark

  Scenario: Pick the light theme
    Given I open the settings
    When I pick the "light" theme
    Then the page turns light
