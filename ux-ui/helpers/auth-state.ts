import { Browser } from '@playwright/test';
import * as crypto from 'crypto';
import * as fs from 'fs';
import * as path from 'path';

import { performOneIdentityLogin } from './oneidentity';
import { hasAuthPrerequisites, missingAuthEnv, targetEnv, uiConfig } from '../utils';

const AUTH_DIR = path.join('playwright', '.auth');
export const AUTH_DEBUG_DIR = path.join('test-results', 'auth-debug');

function toFileSafeSegment(value: string, fallback: string): string {
  const normalized = value
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9._-]+/g, '-')
    .replace(/-+/g, '-')
    .replace(/^-|-$/g, '');
  return normalized || fallback;
}

/** One storageState per browser, worker and target: login once per worker. */
function resolveAuthFile(browserName: string, workerId: string | number): string {
  const targetSegment = toFileSafeSegment(process.env.UI_TARGET ?? 'default-target', 'default-target');
  const userSegment = toFileSafeSegment(uiConfig.username ?? 'default-user', 'default-user');
  const scopeMaterial = [
    targetEnv,
    process.env.UI_TARGET ?? '',
    uiConfig.baseUrl,
    uiConfig.username,
    uiConfig.postLoginUrl ?? '',
    uiConfig.postLoginPath ?? ''
  ].join('|');
  const scopeHash = crypto.createHash('sha256').update(scopeMaterial).digest('hex').slice(0, 12);
  return path.join(AUTH_DIR, `user-${browserName}-w${workerId}-${targetSegment}-${userSegment}-${scopeHash}.json`);
}

export async function ensureAuthState(
  browser: Browser,
  browserName: string,
  workerId: string | number
): Promise<string> {
  if (!hasAuthPrerequisites()) {
    throw new Error(`Missing auth configuration: ${missingAuthEnv().join(', ')}`);
  }

  const authFile = resolveAuthFile(browserName, workerId);
  fs.mkdirSync(path.dirname(authFile), { recursive: true });

  if (!fs.existsSync(authFile)) {
    const setupContext = await browser.newContext();
    try {
      const setupPage = await setupContext.newPage();
      await performOneIdentityLogin(setupPage, uiConfig, AUTH_DEBUG_DIR);
      await setupContext.storageState({ path: authFile });
    } finally {
      await setupContext.close();
    }
  }

  return authFile;
}
