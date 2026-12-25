# ecooorg-scheduler

Cloudflare Worker that dispatches the ecooorg GitHub workflows on time. GitHub's own `schedule` triggers fire
only occasionally.

- Source: `control-center/scheduler/` in `ecooorg/Aether` (moved there 2026-12-25). Aether's Control Center
  deploy workflow publishes it. One cron trigger every minute: the twin experiment loop runs each minute, and
  `PLAN` decides the other dispatches every fifth minute by UTC minute and hour.
- Secret `GITHUB_TOKEN` (owner-provided): fine-grained token with Actions read/write on Aether, Aether_Genesis,
  Aether_Reverse, Aether_Lab, JobSprache and Mosaic (Mosaic added 2026-12-19; the existing token already covers it, verified with 204 responses).
- Aether (Owner decision, 2026-12-25): for Genesis and Reverse the daily `twin-pair-sync.yml` due-check (held while the
  experiment runs) and whatever the Owner's buttons start through the loop. The retired chains are described in `ecooorg/Aether-data` under `archive/`.
- Mosaic lines: `immogr-archive-collector.yml` every 5 minutes, `immogr-archive-processing.yml` every 10 minutes,
  `immogr-candidates-export.yml` daily 03:20 UTC, `data-backup.yml` daily 02:45 UTC. Each has its own concurrency queue.
- Every dispatch result is logged (Workers observability); a non-204 answer is logged as an error.
