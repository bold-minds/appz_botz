# Decisions: Feedling

## Proposals

## Questions

### Q1
Question: How does Feedling run at this time?
Blocks: How you get and open it, how it reads feeds, and what it's built with.
Pick: As a local only website: your browser on this computer opens the Feedling site from an address on this computer, and a small Feedling program on this computer reads the feeds and keeps your items
Why: You said "This is a local only website at this time." Your note of December 8th, 2026 moved the pages out of the Feedling program, so this answer is reworded to match: the program no longer gives your browser the pages (Q7 picks what does). The small program still reads any feed, which a page alone in a browser can't, and keeps your items in files of its own; a phone gets nothing at this time (Q4). Other ways: a page alone in your browser with nothing put on the computer, which reads only the feeds whose sites let a browser page read them, so Browse could list only those, and keeps your items in the browser's storage, which clearing the browser's data wipes; or an app you install on your computer and phone, the apps you kept from the old reader, which reads any feed and puts Feedling on your phone, but is an app rather than a website and means installing it on each device (an iPhone needs Apple's $99 a year membership).
Status: answered: As a local only website: your browser on this computer opens the Feedling site from an address on this computer, and a small Feedling program on this computer reads the feeds and keeps your items
Decided: December 8th, 2026

### Q2
Question: What is Feedling built with?
Blocks: Every part's code.
Pick: TypeScript: Svelte for the pages, and the Feedling program on Node.js
Why: One language for the pages and the program, and the program's own web requests read any feed; changing it later means rewriting the app. Other ways: Python or Go for the program, a second language beside the pages' TypeScript; or Tauri 2, if Feedling becomes an app you install (Q1's other way).
Status: answered: TS+Svelte (FE) / Go (BE)
Decided: December 8th, 2026

### Q3
Question: Where on this computer does Feedling keep your feeds and items?
Blocks: How the store keeps 2,000 items, and how an update keeps them.
Pick: In one database file of Feedling's own (SQLite)
Why: It holds 2,000 kept items with room to spare, isn't cleared with the browser's data, and is one file to copy. The other way: the browser's own storage, which the browser can clear when space runs low or when you clear its data.
Status: answered: json file(s)
Decided: December 8th, 2026

### Q4
Question: Does Feedling open on your phone at this time?
Blocks: What a phone gets at this time.
Pick: No: at this time it opens only in the browser on this computer
Why: You said it is a local only website at this time; its screens already fit a phone for later. Other ways: your phone's browser opens it over your home wifi while this computer is on, and anyone on that wifi could open it too; or the app you install on your phone (Q1's other way), with TestFlight on an iPhone ($99 a year) or the app file on Android.
Status: answered: No: at this time it opens only in the browser on this computer
Decided: December 8th, 2026

### Q5
Question: Your Share screen offers Copy link, Email or another app. On a computer, how should another app work?
Blocks: What the Share screen offers on a computer, and the arrow from the web app to other apps.
Pick: Offer another app only where the browser has its own share menu; Copy link and Email always
Why: On a computer, handing an item to another app needs the browser's own share menu, and not every computer browser has one (Firefox doesn't). With this pick the Share screen is as you approved it wherever that menu exists, and no button does nothing anywhere else. Other ways: always show another app and, where there's no menu, copy the link and say so, which is a button that doesn't do what it says; or take another app off and keep Copy link and Email, the same in every browser but less than you approved.
Status: answered: Offer another app only where the browser has its own share menu; Copy link and Email always
Decided: December 8th, 2026

### Q6
Question: How often should Feedling read your feeds again for new items?
Blocks: How soon new items show up, and how often Feedling asks each feed site.
Pick: When Feedling starts, then every 30 minutes while it runs
Why: No requirement says. New items show up within half an hour, and each site is asked 48 times a day, a gentle pace for the sites. Other ways: every 5 or 10 minutes, new items sooner, but some sites slow down or turn away a reader that asks that often; every hour or more, gentlest on the sites, but items show up later; or only when you ask, which needs a Refresh button your approved design doesn't have.
Status: answered: When Feedling starts, then every 30 minutes while it runs
Decided: December 8th, 2026

### Q7
Question: How is the Feedling site served on this computer?
Blocks: How you get, start and update the site, and what runs on this computer beside the Feedling program.
Pick: Build the site once into plain pages, and a small program on this computer hands them to your browser
Why: The site's screens get everything from the Feedling program, so the pages never need making on request; plain pages are the least to run and update, and your browser sees a real web address, so every screen has its own. Other ways: Astro runs its own program that makes each page when your browser asks, which nothing in Feedling needs and is one more program to keep running and to update; or no program at all, opening the built pages straight from files on disk, which is nothing to start, but a browser won't let those pages call the Feedling program, and the screens' own web addresses don't work.
Status: answered: Astro runs its own program that makes each page when your browser asks ("that's pretty standard development")
Decided: December 8th, 2026

### Q8
Question: How do the Feedling site and the Feedling program reach each other on this computer?
Blocks: The arrow between the web app and the Feedling program, and the Feedling program's API rules.
Pick: Your browser calls the Feedling program directly at its own address on this computer, and the program accepts calls only from the site's address
Why: Nothing sits between them, so there is nothing more to start or to fail; each has its own fixed address on this computer, set in one place. It adds one rule to the program's API (a cross-origin rule): without it your browser would refuse the site's calls, and a rule that let any address in would let any web page you open read and change your feeds. Other ways: the program that hands out the site passes the calls on to the Feedling program, so your browser sees one address and no cross-origin rule is needed, but a plain page-handing program can't do that, so the site would need a bigger one, and a hop that can fail; or one front-door program in front of both, one address for everything, but a third thing to install and start.
Status: answered: Your browser calls the Feedling program directly at its own address on this computer, and the program accepts calls only from the site's address
Decided: December 8th, 2026
