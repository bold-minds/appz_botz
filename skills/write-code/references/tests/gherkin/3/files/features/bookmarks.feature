Feature: Bookmarks

  Scenario: A saved bookmark is listed
    Given a bookmark "Tea shop" is saved
    When I open my bookmarks
    Then I see "Tea shop"
