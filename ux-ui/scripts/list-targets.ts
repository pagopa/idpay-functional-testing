/**
 * Prints, as a JSON array, the portals that have at least one scenario for their feature tag and UI_TAGS.
 * Argument: `all` or one portal. Used by the UX/UI workflow to start only the needed jobs.
 */
import { spawnSync } from 'child_process';
import * as fs from 'fs';
import * as os from 'os';
import * as path from 'path';

// eslint-disable-next-line @typescript-eslint/no-require-imports
const TARGET_TAGS = require('../targets') as Record<string, string>;

const cucumber = path.join(path.dirname(require.resolve('@cucumber/cucumber/package.json')), 'bin', 'cucumber.js');
const requested = (process.argv[2] ?? 'all').trim().toLowerCase();
const candidates = requested === 'all' ? Object.keys(TARGET_TAGS) : [requested];

const withScenarios = candidates.filter((target) => {
  const messages = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'ux-ui-')), 'messages.ndjson');
  const result = spawnSync(process.execPath, [cucumber, '--dry-run', '--format', `message:${messages}`], {
    cwd: path.join(__dirname, '..'),
    env: { ...process.env, UI_TARGET: target },
    encoding: 'utf8'
  });
  if (result.status !== 0 && !fs.existsSync(messages)) {
    throw new Error(`Dry-run failed for ${target}: ${result.stderr}`);
  }
  const pickles = fs
    .readFileSync(messages, 'utf8')
    .split('\n')
    .filter((line) => line.startsWith('{"testCase":')).length;
  console.error(`${target}: ${pickles} scenarios`);
  return pickles > 0;
});

console.log(JSON.stringify(withScenarios));
