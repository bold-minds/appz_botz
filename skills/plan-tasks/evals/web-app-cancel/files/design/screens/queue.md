# Queue screen

The one page: a Send control at the top, then the queue, oldest first. Each job is one row: the file's name and
its status (Waiting, Printing, Printed, Cancelled, Failed).
- A waiting job's row has a Cancel button. A printing or printed job's row has none.
- A Failed row shows the printer's reason under the file name, for example "printer is off".
- When a cancel is refused, the row shows the reason for 3 seconds: "Already printing" or "Already printed".
Route: POST /jobs/{id}/cancel; 200 with the job, or 409 with {"reason": "..."}.
