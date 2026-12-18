import { Given, Then, When } from '@cucumber/cucumber';
import { expect } from '@playwright/test';

import { AUTH_DEBUG_DIR, ensureAuthState, keepAuthState } from '../helpers/auth-state';
import { performOneIdentityLogin } from '../helpers/oneidentity';
import { buildExpectedAuthenticatedUrlRegex, resolveAuthenticatedEntryUrl } from '../helpers/portal-urls';
import { browserName, UiWorld, workerId } from '../support/world';
import { hasAuthPrerequisites, missingAuthEnv, uiConfig } from '../utils';

const LOGIN_TIMEOUT_MS = 180_000;

Given('the user is logged in to the portal', { timeout: LOGIN_TIMEOUT_MS }, async function (this: UiWorld) {
  if (!hasAuthPrerequisites()) {
    if (process.env.CI) {
      throw new Error(`Missing auth configuration: ${missingAuthEnv().join(', ')}`);
    }
    return 'skipped';
  }
  const authFile = await ensureAuthState(this.browser, browserName, workerId);
  await this.openContext(authFile);
});

When('the user logs in to the portal with SPID', { timeout: LOGIN_TIMEOUT_MS }, async function (this: UiWorld) {
  if (!hasAuthPrerequisites()) {
    throw new Error(
      `Missing auth configuration: ${missingAuthEnv().join(', ')}. Set them in the secrets file or in ux-ui/.env.`
    );
  }
  await performOneIdentityLogin(this.page, uiConfig, AUTH_DEBUG_DIR);
  await keepAuthState(this.browser, this.context, browserName, workerId);
});

When('the user opens the reserved area of the portal', async function (this: UiWorld) {
  await this.page.goto(resolveAuthenticatedEntryUrl());
});

Then('the user sees the reserved area of the portal', async function (this: UiWorld) {
  await expect(this.page).toHaveURL(buildExpectedAuthenticatedUrlRegex());
});
