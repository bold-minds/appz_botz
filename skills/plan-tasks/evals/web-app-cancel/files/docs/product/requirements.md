# printq: requirements

## Sending and the queue
**A1. A person sends a file to the printer from the queue page.**
From: design/screens/queue.md
**A2. The queue shows every job, oldest first, with its status.**
From: design/screens/queue.md
**A3. Jobs print one at a time, oldest first.**
From: design/screens/queue.md

## Cancelling
**B1. A waiting job can be cancelled; it shows Cancelled and is never printed.**
From: design/screens/queue.md
**B2. A job that is printing or printed can't be cancelled, and the person is told why: "Already printing" or "Already printed".**
From: design/screens/queue.md
**B3. A cancelled job is still Cancelled after printq restarts, and is never printed.**
From: design/screens/queue.md

## When printing fails
**B4. When the printer is off or unplugged, the job shows Failed with the printer's reason, and the jobs behind it still print once it is back.**
From: design/screens/queue.md
**B5. The queue page shows within 1 second with 500 jobs in the queue.**
From: design/screens/queue.md
