# See a job fail when the printer is off

Shows: a job sent while the printer is off shows Failed with the reason.
Design: design/screens/queue.md

## Journey
Given the printer is off, when the person sends a file, then it shows Failed with the printer's reason.

## Scenarios
1. Given "the printer isn't answering" (it is off or unplugged), when the person sends a file, then it shows Failed with the printer's reason, so they check the printer and send it again. (B4)
2. Given a failed job and a waiting job behind it, when the printer is back, then the waiting job prints. (B4)
3. Given 500 jobs in the queue, when the person opens the queue page, then it shows within 1 second. (B5)

## Changelog
