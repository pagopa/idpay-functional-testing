import { IWorldOptions, setWorldConstructor, World } from '@cucumber/cucumber';
import { Browser, BrowserContext, Page } from '@playwright/test';
import * as path from 'path';

import { uiConfig } from '../utils';

export const browserName = process.env.UI_BROWSER ?? 'chromium';
export const workerId = process.env.CUCUMBER_WORKER_ID ?? '0';
const VIDEO_DIR = path.join('test-results', 'videos');

export type VideoMode = 'off' | 'on' | 'retain-on-failure';

/** One BrowserContext and Page per scenario; the Browser is shared per worker (hooks.ts). */
export class UiWorld extends World {
  browser!: Browser;
  context!: BrowserContext;
  page!: Page;
  readonly videoMode: VideoMode;

  constructor(options: IWorldOptions) {
    super(options);
    const mode = (options.parameters?.video ?? process.env.UI_VIDEO ?? 'off') as string;
    if (!['off', 'on', 'retain-on-failure'].includes(mode)) {
      throw new Error(`Unsupported video mode '${mode}'. Allowed values: off, on, retain-on-failure`);
    }
    this.videoMode = mode as VideoMode;
  }

  async openContext(storageState?: string): Promise<Page> {
    if (this.context) {
      await this.context.close();
    }
    this.context = await this.browser.newContext({
      baseURL: uiConfig.baseUrl || undefined,
      locale: 'it-IT',
      storageState,
      recordVideo: this.videoMode === 'off' ? undefined : { dir: VIDEO_DIR, size: { width: 1280, height: 720 } },
      viewport: { width: 1280, height: 720 }
    });
    this.page = await this.context.newPage();
    return this.page;
  }
}

setWorldConstructor(UiWorld);
