- `{key1}`: errors and the usage now go to the error stream; what tally shows stays on the output
  Test: `commands/`
- `{key2}`: the usage words are in a JSON file the commands embed
  Test: none: tally says the same words, read from the file

## Note
Each error now has its own case in the tests, and every unit test marks its Arrange, Act and Assert.
