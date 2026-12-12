Feature: Finish a task

  Scenario: A finished task is marked done
    Given the task "Pay rent" is open
    When I finish "Pay rent"
    Then the answer says "Pay rent" is done
