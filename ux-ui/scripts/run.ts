/**
 * Runs Cucumber once per portal: UI_TARGET if it names one portal, otherwise every portal
 * in ui_targets of the secrets file (environment from conf/settings.yaml or PARI_TARGET_ENV).
 * Extra arguments go to cucumber-js, e.g. `--profile demo`.
 */
import { spawnSync } from 'child_process';
import * as dotenv from 'dotenv';
import * as path from 'path';

dotenv.config({ path: path.join(__dirname, '..', '.env') });

// eslint-disable-next-line @typescript-eslint/no-require-imports
const TARGET_TAGS = require('../targets') as Record<string, string>;
// Loaded after dotenv, so that .env values are seen.
// eslint-disable-next-line @typescript-eslint/no-require-imports
const { listSecretTargets, targetEnv } = require('../utils') as typeof import('../utils');

const cucumber = path.join(path.dirname(require.resolve('@cucumber/cucumber/package.json')), 'bin', 'cucumber.js');
const requested = (process.env.UI_TARGET ?? '').trim().toLowerCase();

let targets: string[];
if (requested && requested !== 'all') {
  targets = [requested];
} else {
  const fromSecrets = listSecretTargets();
  targets = fromSecrets.filter((target) => target in TARGET_TAGS);
  const unknown = fromSecrets.filter((target) => !(target in TARGET_TAGS));
  if (unknown.length) {
    console.warn(`Skipping ui_targets without a feature tag in targets.js: ${unknown.join(', ')}`);
  }
}

if (!targets.length) {
  // No secrets file: one run with the values of .env.
  targets = [requested];
}

let failed = false;
for (const target of targets) {
  if (target) {
    console.log(`\n=== ${target} (${targetEnv}) ===`);
  }
  const result = spawnSync(process.execPath, [cucumber, ...process.argv.slice(2)], {
    stdio: 'inherit',
    env: { ...process.env, UI_TARGET: target }
  });
  failed = failed || result.status !== 0;
}
process.exit(failed ? 1 : 0);
