# printq: milestones

## The whole app
Parts:
- `page`: the queue page in the browser
- `server`: the page and its JSON routes
- `queue`: the jobs, oldest first, in the jobs file
- `worker`: prints each job in turn with lp

Arrows:
- `page` -> `server`: send, list and cancel requests
- `server` -> `queue`: add, list and cancel
- `worker` -> `queue`: claim, done and failed
- `worker` -> `lp`: the file to print

Outside edges:
- `lp`: the system's print command

## Milestone 1: Send and see the queue
After it, a person can: send a file and watch it wait, print and finish in the queue.
Requirements: A1, A2, A3

Flows:
- `send-and-print`: a person sends a file and sees it go from Waiting to Printed
- `see-the-queue`: a person sees every job, oldest first, with its status

Parts:
- adds `page`: the Send control and the queue list
- adds `server`: GET /, GET /jobs, POST /jobs
- adds `queue`: Add, List, Claim, Done
- adds `worker`: prints with lp

Arrows:
- adds `page` -> `server`: send and list
- adds `server` -> `queue`: add and list
- adds `worker` -> `queue`: claim and done
- adds `worker` -> `lp`: the file to print

Frame:
- install: `task install` puts `printq` on the PATH
- start: `printq`, which serves 127.0.0.1:8631
- stop: Ctrl-C
- update: `task install` again from the newer code
- release to test: a tag `vX.Y.Z-rc.N` and its build

## Milestone 2: Cancel, and when printing fails
After it, a person can: cancel a waiting job, see why a job can't be cancelled, and see a job fail when the printer is off while the rest still print.
Requirements: B1, B2, B3, B4, B5

Flows:
- `cancel-a-job`: a person cancels a waiting job in the queue, it shows Cancelled, and the others print
- `printer-off`: a person sends a job while the printer is off; it shows Failed with the reason, and the next job prints once the printer is back

Parts:
- changes `queue`: Cancel, and Failed with a reason
- changes `worker`: skips cancelled jobs; marks a job Failed with lp's reason and goes on
- changes `server`: POST /jobs/{id}/cancel
- changes `page`: the Cancel button, the refusal's reason, the Failed row

Arrows:
- changes `page` -> `server`: the cancel request
- changes `server` -> `queue`: cancel
- changes `worker` -> `queue`: failed

## Cross-cutting
| Concern | Owner | How, or why N/A |
|---|---|---|
| install | Milestone 1 | `task install` |
| start | Milestone 1 | `printq` |
| background running | N/A | runs while its window is open |
| first run | Milestone 1 | no jobs file yet: an empty queue |
| config | N/A | no settings |
| data upgrades | Milestone 2 | old jobs files have no Cancelled or Failed; they read as before |
| error states | Milestone 2 | refusals and printer failures |
| sign-in and sign-out | N/A | one person, local |
| docs | Milestone 1 | the README |
| release | Milestone 1 | a version tag |
| update | Milestone 1 | `task install` again |

## Not in any milestone yet
None.
