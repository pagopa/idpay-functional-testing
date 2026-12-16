import 'allure-cucumberjs';
import * as fs from 'fs';
import { After, AfterAll, Before, BeforeAll, setDefaultTimeout, Status } from '@cucumber/cucumber';
import { Browser, chromium, firefox, webkit } from '@playwright/test';
import * as allure from 'allure-js-commons';

import { browserName, UiWorld } from './world';

setDefaultTimeout(60_000);

const BROWSERS: Record<string, typeof chromium> = { chromium, firefox, webkit };

let browser: Browser;

BeforeAll(async function () {
  const launcher = BROWSERS[browserName];
  if (!launcher) {
    throw new Error(`Unsupported UI_BROWSER '${browserName}'. Allowed values: ${Object.keys(BROWSERS).join(', ')}`);
  }
  browser = await launcher.launch({
    headless: process.env.HEADED !== '1',
    channel: process.env.UI_BROWSER_CHANNEL || undefined
  });
});

Before(async function (this: UiWorld) {
  this.browser = browser;
  await this.openContext();
  if (process.env.UI_TARGET) {
    await allure.parentSuite(process.env.UI_TARGET);
  }
});

After(async function (this: UiWorld, { result }) {
  if (result?.status === Status.FAILED && this.page && !this.page.isClosed()) {
    const screenshot = await this.page.screenshot({ fullPage: true }).catch(() => undefined);
    if (screenshot) {
      this.attach(screenshot, 'image/png');
    }
    this.attach(`URL: ${this.page.url()}`, 'text/plain');
  }
  // The video is complete only after the context is closed.
  const video = this.videoMode === 'off' ? null : this.page?.video();
  await this.context?.close();
  if (video) {
    const videoPath = await video.path();
    const keep = this.videoMode === 'on' || result?.status === Status.FAILED;
    if (keep && fs.existsSync(videoPath)) {
      this.attach(fs.readFileSync(videoPath), 'video/webm');
    } else {
      fs.rmSync(videoPath, { force: true });
    }
  }
});

AfterAll(async function () {
  await browser?.close();
});
