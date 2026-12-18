import { Browser, BrowserContext } from '@playwright/test';
import * as crypto from 'crypto';
import * as fs from 'fs';
import * as path from 'path';

import { performOneIdentityLogin } from './oneidentity';
import { buildExpectedAuthenticatedUrlRegex, resolveAuthenticatedEntryUrl } from './portal-urls';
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

const SAVE_ATTEMPTS = 6;

/**
 * The portal stores its session a few seconds after landing on it: save the state, check that it opens
 * the reserved area in a new context, otherwise wait and save again.
 */
async function saveReusableState(browser: Browser, setupContext: BrowserContext, authFile: string): Promise<void> {
  const reservedArea = buildExpectedAuthenticatedUrlRegex();
  for (let attempt = 1; attempt <= SAVE_ATTEMPTS; attempt++) {
    await setupContext.storageState({ path: authFile });
    const checkContext = await browser.newContext({ storageState: authFile });
    try {
      const page = await checkContext.newPage();
      await page.goto(resolveAuthenticatedEntryUrl(), { waitUntil: 'domcontentloaded' });
      const leftPortal = await page
        .waitForURL((url) => !reservedArea.test(url.toString()), { timeout: 5000 })
        .then(() => true)
        .catch(() => false);
      if (!leftPortal) {
        return;
      }
    } finally {
      await checkContext.close();
    }
    await new Promise((resolve) => setTimeout(resolve, 3000));
  }
  fs.rmSync(authFile, { force: true });
  throw new Error('The saved login does not reopen the reserved area of the portal in a new browser context.');
}

/** Saves a login made by a scenario, so that later scenarios reuse it instead of logging in again. */
export async function keepAuthState(
  browser: Browser,
  context: BrowserContext,
  browserName: string,
  workerId: string | number
): Promise<void> {
  const authFile = resolveAuthFile(browserName, workerId);
  if (fs.existsSync(authFile)) {
    return;
  }
  fs.mkdirSync(path.dirname(authFile), { recursive: true });
  await saveReusableState(browser, context, authFile).catch((error: Error) =>
    console.warn(`Login not saved for reuse: ${error.message}`)
  );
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
      await saveReusableState(browser, setupContext, authFile);
    } finally {
      await setupContext.close();
    }
  }

  return authFile;
}
