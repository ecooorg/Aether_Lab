// ecooorg-scheduler (Cloudflare Worker): dispatches GitHub workflows on time, because GitHub's own schedule
// triggers mostly do not fire (C5.0: 1 of 96; Reverse pulse 5 of 48 a day). One cron trigger, every 5 minutes;
// PLAN decides by UTC minute and hour. Chains get trigger=external and then neither self-chain nor idle-wait.
// Secret GITHUB_TOKEN: fine-grained token with Actions read/write on the listed repositories (set by the owner).
// Deployed through the Cloudflare API; this file is the reviewed source.
const EXT = { trigger: 'external' };
const EVERY_3H = [0, 3, 6, 9, 12, 15, 18, 21];
export const PLAN = [
  // [minutes, hours (null = every hour), repository, workflow, inputs]
  [[7], null, 'Aether_Genesis', 'lab-submission.yml', EXT],
  [[7], null, 'Aether_Reverse', 'aether_lab_submit.yml', EXT],
  [[7], null, 'Aether_Lab', 'lab-session.yml', EXT],
  [[0, 30], null, 'Aether_Lab', 'ace_watchdog.yml', EXT],
  [[10, 25, 40, 55], null, 'Aether_Reverse', 'aether_test_evolution.yml', null],
  [[12, 42], null, 'Aether_Genesis', 'stage-b-shadow.yml', null], // backstop of the self-chaining shadow cycle (2026-12-18)
  [[33], null, 'Aether_Lab', 'data-archive.yml', null], // permanent data archive into main and Aether-data (2026-12-19)
  [[15, 45], null, 'Aether_Reverse', 'aether_pulse.yml', null],
  [[20], EVERY_3H, 'Aether_Reverse', 'health-check.yml', null],
  [[20], EVERY_3H, 'Aether_Genesis', 'health-check.yml', null],
  [[20], EVERY_3H, 'Aether_Lab', 'health-check.yml', null],
  [[50], [5], 'JobSprache', 'monitor.yml', null],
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
