// ecooorg-scheduler (Cloudflare Worker): dispatches GitHub workflows on time, because GitHub's own schedule
// triggers mostly do not fire (C5.0: 1 of 96; Reverse pulse 5 of 48 a day). One cron trigger, every 5 minutes;
// PLAN decides by UTC minute and hour. Chains get trigger=external and then neither self-chain nor idle-wait.
// Secret GITHUB_TOKEN: fine-grained token with Actions read/write on the listed repositories (set by the owner).
// Deployed through the Cloudflare API; this file is the reviewed source.
const EXT = { trigger: 'external' };
const EVERY_3H = [0, 3, 6, 9, 12, 15, 18, 21];
const EVERY_TICK = [0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55];
const EVERY_10 = [0, 10, 20, 30, 40, 50];
export const PLAN = [
  // [minutes, hours (null = every hour), repository, workflow, inputs]
  [[7], null, 'Aether_Genesis', 'lab-submission.yml', EXT],
  [[7], null, 'Aether_Reverse', 'aether_lab_submit.yml', EXT],
  [[7], null, 'Aether_Lab', 'lab-session.yml', EXT],
  [[0, 30], null, 'Aether_Lab', 'ace_watchdog.yml', EXT],
  [[10, 25, 40, 55], null, 'Aether_Reverse', 'aether_test_evolution.yml', null],
  [[12, 42], null, 'Aether_Genesis', 'stage-b-shadow.yml', null], // backstop of the self-chaining shadow cycle (2026-12-18)
  [[33], null, 'Aether_Lab', 'data-archive.yml', null], // permanent data archive into main and Aether-data (2026-12-19)
  [[48], [0, 6, 12, 18], 'Aether_Lab', 'arena.yml', { mode: 'round' }], // cross-arena: 4 rounds a day, skipped while config/arena.json is disabled (2026-12-20)
  [[18], [23, 5, 11, 17], 'Aether_Reverse', 'aether_arena_patch.yml', null], // cross-arena: Reverse writes patches for the Genesis twin, an hour before each round
  [[18], [23, 5, 11, 17], 'Aether_Genesis', 'arena-patch.yml', null], // cross-arena: Genesis writes patches for the Reverse twin
  [[0], [13], 'Aether_Reverse', 'aether_arena_patch.yml', null], // as deployed 2026-12-20: still fires daily although added as a one-off
  [[0], [13], 'Aether_Genesis', 'arena-patch.yml', null], // as deployed 2026-12-20: still fires daily although added as a one-off
  [[15, 45], null, 'Aether_Reverse', 'aether_pulse.yml', null],
  [[20], EVERY_3H, 'Aether_Reverse', 'health-check.yml', null],
  [[20], EVERY_3H, 'Aether_Genesis', 'health-check.yml', null],
  [[20], EVERY_3H, 'Aether_Lab', 'health-check.yml', null],
  [[23], null, 'Aether', 'sync-execution-register.yml', null], // hourly register reconciliation; its GitHub schedule did not fire
  [[50], [5], 'JobSprache', 'monitor.yml', null],
  // Mosaic (public repository, no Actions-minutes cost). Its own GitHub cron fired about once in five hours (2026-12-19).
  [EVERY_TICK, null, 'Mosaic', 'immogr-archive-collector.yml', null], // source collection, every 5 minutes (own queue)
  [EVERY_10, null, 'Mosaic', 'immogr-archive-processing.yml', null], // property extraction, every 10 minutes (own queue)
  [[17], [3], 'Mosaic', 'immogr-candidates-export.yml', null], // daily external-search candidates HTML into Mosaic-data
  [[41], [2], 'Mosaic', 'data-backup.yml', null], // nightly D1/R2 backup into Mosaic-data
];
async function dispatch(env, repo, workflow, inputs) {
  const body = { ref: 'main' };
  if (inputs) body.inputs = inputs;
  const r = await fetch(`https://api.github.com/repos/ecooorg/${repo}/actions/workflows/${workflow}/dispatches`, {
    method: 'POST',
    headers: { Authorization: `Bearer ${env.GITHUB_TOKEN}`, Accept: 'application/vnd.github+json', 'User-Agent': 'ecooorg-scheduler', 'X-GitHub-Api-Version': '2022-11-28' },
    body: JSON.stringify(body),
  });
  return `${repo}/${workflow} -> ${r.status}${r.ok ? '' : ` ${(await r.text()).slice(0, 200)}`}`;
}
export function due(date) {
  const m = date.getUTCMinutes(), h = date.getUTCHours();
  return PLAN.filter(([mins, hours]) => mins.some(x => m >= x && m < x + 5) && (!hours || hours.includes(h)));
}
export default {
  async scheduled(event, env) {
    if (!env.GITHUB_TOKEN) { console.log('GITHUB_TOKEN secret is not set'); return; }
    const list = due(new Date(event.scheduledTime));
    if (!list.length) return;
    const results = await Promise.all(list.map(([, , r, w, i]) => dispatch(env, r, w, i)));
    for (const line of results) (line.includes('-> 204') ? console.log : console.error)(line);
  },
  async fetch() { return new Response(JSON.stringify(PLAN.map(p => p.slice(0, 4))), { headers: { 'content-type': 'application/json' } }); },
};
