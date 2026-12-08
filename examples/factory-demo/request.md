# Request

Add a correct `median()` to the stats module: `sample_app.stats.median` returns the upper middle
element for even-length input instead of the mean of the two middle elements (the seeded bug in
`examples/sample-app`). Fix it, keep odd-length and empty-list behaviour, and prove it with tests.
