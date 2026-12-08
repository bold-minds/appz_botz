# Read and write amounts

Shows: a program reads "12.50" as 1250 cents and writes it back.
Design: design/api.md#money

## Journey
Given the text "12.50", when a program reads it and writes it back, then it gets 1250 cents and "12.50".

## Scenarios
1. Given "12.50", when a program reads it, then it gets 1250 cents. (A1)
2. Given "12.5.0", "abc" or nothing, when a program reads it, then it gets an error naming the text, so it fixes the amount. (A2)
3. Given 1250 cents, when a program writes it, then it gets "12.50". (A3)

## Changelog
