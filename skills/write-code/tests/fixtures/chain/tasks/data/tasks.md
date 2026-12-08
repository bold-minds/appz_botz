# Tasks: Tally, Milestone 1: Count things and see them

## Scenario → test
- `01-1` part `TestCountsAddCountsOneMore`: `counts` in `Tally`
- `01-2` part `TestCountsListsMostFirst`: `counts` in `Tally`
- `01-3` flow `TestAddAndShow`: `add-and-show`

## Tests
Part:
- `TestCountsAddCountsOneMore` in `counts/counts_test.go`: `counts` in `Tally`; 01-1
- `TestCountsListsMostFirst` in `counts/counts_test.go`: `counts` in `Tally`; 01-2
Attach:
- `TestCountsKeepsEachCountInTheFile` in `attach/counts_file_test.go`: (1) `Tally` -> `Tally file`; what crosses
- `TestCountsNotKeptWhenTheFileCantBeWritten` in `attach/counts_file_test.go`: (1) `Tally` -> `Tally file`; how it fails
- `TestCommandsAddAndShowCallCounts` in `attach/commands_counts_test.go`: (a) `commands` -> `counts`; what crosses
- `TestCommandsPrintACountsErrorAndExitOne` in `attach/commands_counts_test.go`: (a) `commands` -> `counts`; how it fails
Flow:
- `TestAddAndShow` in `flows/add_and_show_test.go`: `add-and-show`; 01-3

## Tasks

### T1: frame
Builds: a stand-in behind each new interface: `commands` and `counts` in Tally; the tally command installs with go install and starts by its name; the flow test written red
Tests: `TestAddAndShow`
Parts:
- stand-ins for `commands` and `counts`: about 40
- the tally command installing with go install and starting by its name: about 50
- the flow test written red: about 30
Lines: about 120
Waits on: nothing
Runs beside: nothing

### T2: part `commands` in `Tally`
Builds: tally add and tally show
Tests: none
Lines: about 60
Waits on: T1
Runs beside: T3, T4

### T3: part `counts` in `Tally`
Builds: Open(file), Add(thing) and List(), most first
Tests: `TestCountsAddCountsOneMore`, `TestCountsListsMostFirst`
Lines: about 90
Waits on: T1
Runs beside: T2

### T4: attach (1) `Tally` -> `Tally file`
Builds: counts on a temporary folder: each count saved in the file, and a file that can't be written
Tests: `TestCountsKeepsEachCountInTheFile`, `TestCountsNotKeptWhenTheFileCantBeWritten`
Lines: about 70
Waits on: T1, T3
Runs beside: T2, T5

### T5: attach (a) `commands` -> `counts`
Builds: commands calling Open(file), Add(thing) and List() on counts, and printing an error from counts and exiting 1
Tests: `TestCommandsAddAndShowCallCounts`, `TestCommandsPrintACountsErrorAndExitOne`
Lines: about 70
Waits on: T1, T2, T3
Runs beside: T4
