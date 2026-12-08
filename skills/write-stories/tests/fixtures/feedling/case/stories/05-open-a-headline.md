# Open a headline

Shows: You open a headline in place to read its summary, and Read article opens the whole article.
Design: screens/opened.html (9. Opened item)

## Journey
Given All items shows "Saving bean seed for next spring" from Marrow Garden Journal
When you open the headline
Then it opens in place with its summary and Read article

## Scenarios
1. Given All items shows "Saving bean seed for next spring" from Marrow Garden Journal, When you open the headline, Then it opens in place with its summary, "Leave the best few pods on the plant until they rattle when you shake them.", and Read article below it (A7, A9)
2. Given "Saving bean seed for next spring" is open in place, When you choose Read article, Then the whole article of "Saving bean seed for next spring" opens (A9)

## Changelog
