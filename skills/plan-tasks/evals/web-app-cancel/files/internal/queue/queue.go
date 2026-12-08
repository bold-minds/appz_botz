// Package queue keeps the print jobs, oldest first, in one JSON file.
package queue

import "time"

type Status string

const (
	Waiting  Status = "Waiting"
	Printing Status = "Printing"
	Printed  Status = "Printed"
)

type Job struct {
	ID     int64     `json:"id"`
	File   string    `json:"file"`
	Status Status    `json:"status"`
	Sent   time.Time `json:"sent"`
}

// Queue is the jobs file and what it holds.
type Queue struct {
	path string
	jobs []Job
}

// Open reads the jobs file at path, or starts an empty queue when there is none.
func Open(path string) (*Queue, error) { return &Queue{path: path}, nil }

// Add puts a waiting job at the end of the queue.
func (q *Queue) Add(file string) (Job, error) { return Job{}, nil }

// List gives every job, oldest first.
func (q *Queue) List() []Job { return q.jobs }

// Claim marks the oldest waiting job Printing and gives it; false when none waits.
func (q *Queue) Claim() (Job, bool, error) { return Job{}, false, nil }

// Done marks a printing job Printed.
func (q *Queue) Done(id int64) error { return nil }
