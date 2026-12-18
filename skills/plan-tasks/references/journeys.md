# Journeys and chaos tests

## A journey
- A journey is what one person does from start to end, across several scenarios. When something in its flow can go wrong, one of them is that thing going wrong.
- A journey follows a flow of the milestone and walks scenarios of its stories, in the order a person does them: two or more of them, or its only one.
- Every flow of the milestone has a journey.
- A journey's walk isn't part of another journey's.
- Every scenario that shows a failure is walked by a journey, and it is never the journey's last step, unless it is the only one, because after it the journey shows people getting on.

## Chaos tests
- Every failure whose last arrow is added in this milestone has exactly one chaos test. No other failure has one.

## Where the journeys go
- In the list, a `journeys` task comes after every other task except a `change`, and waits on each of them, directly or through other tasks.
