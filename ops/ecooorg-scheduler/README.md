# ecooorg-scheduler

Cloudflare Worker that dispatches the ecooorg GitHub workflows on time. GitHub's own `schedule` triggers fire
only occasionally (C5.0: 1 of 96 ticks; Aether_Reverse pulse 5 of 48 a day), and chains that waited for their slot
inside a running job burned up to 50 minutes per hour.

- Source: `worker.js` (this folder). Deployed through the Cloudflare API as script `ecooorg-scheduler`, one cron
  trigger `*/5 * * * *`; `PLAN` decides by UTC minute and hour.
- Secret `GITHUB_TOKEN` (owner-provided): fine-grained token with Actions read/write on Aether_Genesis,
  Aether_Reverse, Aether_Lab, JobSprache and Mosaic (Mosaic added 2026-12-19; until the token covers it, GitHub answers
  404 for the Mosaic lines and the worker logs them as errors, nothing else breaks).
- Chains (`lab-session.yml`, `ace_watchdog.yml`, Genesis `lab-submission.yml`, Reverse `aether_lab_submit.yml`)
  receive `trigger=external`; while such runs exist they neither self-chain nor wait for a slot. Without the worker
  the old self-chains take over again.
- Mosaic lines: `immogr-archive-collector.yml` every 5 minutes, `immogr-archive-processing.yml` every 10 minutes,
  `immogr-candidates-export.yml` daily 03:20 UTC, `data-backup.yml` daily 02:45 UTC. Each has its own concurrency queue.
- Every dispatch result is logged (Workers observability); a non-204 answer is logged as an error.
