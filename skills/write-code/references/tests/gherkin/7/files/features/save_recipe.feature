Feature: Save a recipe

  Scenario: A saved recipe goes in your box
    Given Pancakes is in the catalog
    When you save Pancakes
    Then the answer is 201 with Pancakes and its 4 ingredients, and Pancakes is in your recipe box
