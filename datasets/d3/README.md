# Deliverable 3 datasets

The small lifecycle-event dataset and its expected analytics result are
committed reference artifacts. The large dataset is generated automatically
the first time you run the large job and is intentionally ignored by Git.

The helper files that generate, load, and validate these datasets are supplied
complete. Do not run or modify them directly. Use `scripts/d3/analytics.sh`,
which performs the required preparation for you.

## Run and validate the Hadoop job

Use the supplied analytics command instead of locating the Hadoop Streaming
JAR or constructing YARN options manually:

```bash
./scripts/d3/analytics.sh run small
./scripts/d3/analytics.sh inspect small
./scripts/d3/analytics.sh validate small
```

Replace `small` with `large` to use the generated 100,000-event dataset. The
`run` command verifies and loads the selected dataset, removes only its fixed
HDFS output directory, and submits the mapper and reducer. The `inspect`
command prints every `part-*` result file. The `validate` command compares the
parsed HDFS result with the independent oracle without requiring a particular
line order.
