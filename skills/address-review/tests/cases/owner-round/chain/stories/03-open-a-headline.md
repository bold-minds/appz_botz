# Open a headline

Shows: You tap a headline to open it in place with its summary, and Read article opens the whole article.
Design: screens/opened.html (9. Opened item)

## Journey
Given All items shows "The new Go release is out" from The Go Blog, When you tap it and then tap Read article, Then it opens in place with its summary and Read article, and the whole article opens.

## Scenarios
1. Given All items lists "The new Go release is out" from The Go Blog, When you tap that headline, Then it opens in place and shows its summary, "This release makes the new garbage collector the default and speeds up builds...", with Read article, while the other headlines stay headlines only, and summary text longer than the line wraps onto several lines instead of being cut off. (A9, A7, A34)
2. Given "The new Go release is out" is open, When you tap Read article, Then the whole article opens in a new browser tab. (A9)
3. Given "The new Go release is out" is open, When you tap that headline again, Then it closes back to its headline. (accepted P3, December 8th, 2026)
4. Given "The new Go release is out" is open, When you tap "Notes on running coding agents in a sandbox", Then "The new Go release is out" closes back to its headline and "Notes on running coding agents in a sandbox" opens. (accepted P5, December 8th, 2026)

## Changelog
- December 11th, 2026: all scenarios and the Journey now use the approved feeds The Go Blog and Simon Willison's Weblog, with their headlines, in place of Marrow Garden Journal and The Slow Rail.
