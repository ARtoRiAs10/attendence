Feature: Face attendance
  Scenario: Recognized face marked once per day
    Given an enrolled person
    When their face image is uploaded twice
    Then today's attendance contains exactly one row for them
  Scenario: Enrollment requires an admin token
    Given no admin token is supplied
    When enrollment is attempted
    Then it is rejected with 401
