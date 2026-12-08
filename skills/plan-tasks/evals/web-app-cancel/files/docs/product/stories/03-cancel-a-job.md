# Cancel a job

Shows: a person cancels a waiting job and it is never printed.
Design: design/screens/queue.md

## Journey
Given three waiting jobs, when the person cancels the second, then it shows Cancelled and the other two print.

## Scenarios
1. Given three waiting jobs, when the person cancels the second, then it shows Cancelled, it is never printed, and the other two print. (B1)
2. Given a job that is printing, when the person cancels it, then it keeps printing and they are told "Already printing". (B2)
3. Given a job that has printed, when the person cancels it, then it stays Printed and they are told "Already printed". (B2)
4. Given a cancelled job, when printq is stopped and started again, then the job is still Cancelled and is never printed. (B3)

## Changelog
