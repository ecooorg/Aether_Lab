# workflow-logs

Written only by `.github/workflows/archive_workflow_logs.yml` on `main` (script `.github/scripts/archive_workflow_logs.py`).
Never edit by hand. Nothing here is ever deleted. Since 2026-12-19 (Core C2) failed runs are kept in full
(`.log.gz`, timestamps stripped), successful runs as a summary (`.summary.gz`), cancelled and skipped runs as a header
naming the replacing run (`.header.gz`); earlier files are full logs.

- `workflow-logs/<workflow>/<YYYY-MM-DD>/<run_id>-a<attempt>-<conclusion>.log.gz`: full log of one run attempt
  (header with run metadata, then every job log). Read with `zcat` or Python `gzip`.
- `workflow-logs/_index/<YYYY-MM-DD>.tsv`: one line per run attempt created that day (UTC): run id, attempt, workflow,
  conclusion, created time, outcome (`archived` or `unavailable: <reason>`), path, compressed bytes.
- `workflow-logs/_state.json`: `cursor` (every run created before it is handled) and download failure counts.
