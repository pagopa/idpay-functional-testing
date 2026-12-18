import * as fs from 'fs';
import * as path from 'path';
import { parse } from 'yaml';

export type UiConfig = {
  baseUrl: string;
  loginPath: string;
  postLoginPath: string;
  postLoginUrl: string;
  username: string;
  password: string;
  loginButtonTestId: string;
  loginButtonName: string;
  spidButtonTestId: string;
  idpButtonTestId: string;
  usernameLabel: string;
  passwordLabel: string;
  submitButtonName: string;
  consentButtonName: string;
  cookieButtonName: string;
  institutionName: string;
  productButtonName: string;
  dismissButtonName: string;
  enableGenericLoginFallbacks: boolean;
};

/** One user of a portal: users.<name> in ui_targets.<portal>. */
type UiUserSecrets = {
  username?: string;
  password?: string;
  /** Institution (merchant, producer) to choose on Selfcare. */
  name?: string;
  role?: string;
};

type UiTargetSecrets = {
  base_url?: string;
  login_path?: string;
  post_login_path?: string;
  post_login_url?: string;
  users?: Record<string, UiUserSecrets>;
  /** user_portal: initiative -> portal URL of that initiative. */
  initiatives?: Record<string, string>;
  login_button_testid?: string;
  login_button_name?: string;
  spid_button_testid?: string;
  idp_button_testid?: string;
  username_label?: string;
  password_label?: string;
  submit_button_name?: string;
  consent_button_name?: string;
  cookie_button_name?: string;
  product_button_name?: string;
  dismiss_button_name?: string;
  enable_generic_login_fallbacks?: string | boolean;
};

type UiTargetDefaults = {
  loginPath?: string;
  postLoginPath?: string;
  postLoginUrl?: string;
  loginButtonName?: string;
  productButtonName?: string;
  dismissButtonName?: string;
  /** Login ends on the portal (base URL) instead of the Selfcare dashboard. */
  landsOnPortal?: boolean;
};

function toBoolean(value: string | boolean | undefined, fallback: boolean): boolean {
  if (typeof value === 'boolean') {
    return value;
  }
  if (typeof value === 'string') {
    return value.toLowerCase() === 'true';
  }
  return fallback;
}

function normalizeUiTargetName(targetName: string): string {
  return targetName.trim().toLowerCase();
}

const REPO_ROOT = path.resolve(__dirname, '..', '..');

// conf/settings.yaml is shared with the BDD tests; PARI_SECRET_PATH and PARI_TARGET_ENV override it.
const sharedSettings = parse(fs.readFileSync(path.join(REPO_ROOT, 'conf', 'settings.yaml'), 'utf8')) as {
  SECRET_PATH: string;
  TARGET_ENV: string;
};

export const targetEnv = process.env.PARI_TARGET_ENV || sharedSettings.TARGET_ENV;

function resolveSecretPath(value: string): string {
  if (path.isAbsolute(value) || fs.existsSync(value)) {
    return value;
  }
  return path.join(REPO_ROOT, value);
}

type SecretFile = Record<string, { ui_targets?: Record<string, UiTargetSecrets> } | undefined>;

function secretFilePath(): string {
  return resolveSecretPath(process.env.PARI_SECRET_PATH || sharedSettings.SECRET_PATH);
}

/** Portals in ui_targets of the selected environment; empty when there is no secrets file. */
export function listSecretTargets(): string[] {
  const secretPath = secretFilePath();
  if (!fs.existsSync(secretPath)) {
    if (process.env.PARI_SECRET_PATH) {
      throw new Error(`PARI_SECRET_PATH points to a missing file: ${secretPath}`);
    }
    return [];
  }
  const parsed = JSON.parse(fs.readFileSync(secretPath, 'utf8')) as SecretFile;
  return Object.keys(parsed[targetEnv]?.ui_targets ?? {});
}

/** Where the portal values came from, shown when URL or credentials are missing. */
let secretStatus = '';

/** UI_USER if set, otherwise the first user of the portal. */
function selectUser(target: UiTargetSecrets | null): UiUserSecrets | null {
  if (!target) {
    return null;
  }
  const users = new Map(Object.entries(target.users ?? {}));
  const requested = (process.env.UI_USER ?? '').trim();
  if (requested) {
    const user = users.get(requested);
    if (!user) {
      throw new Error(
        `Missing user '${requested}' in ui_targets.${uiTargetName}.users. Available: ${[...users.keys()].join(', ')}`
      );
    }
    secretStatus += `, user '${requested}'`;
    return user;
  }
  const [first] = users.entries();
  if (first) {
    secretStatus += `, user '${first[0]}' (first one; UI_USER chooses another)`;
    return first[1];
  }
  return null;
}

/** user_portal has no base_url: the portal of the initiative (UI_INITIATIVE, otherwise the first one). */
function initiativeUrl(target: UiTargetSecrets | null): string | undefined {
  const initiatives = target?.initiatives ?? {};
  const requested = (process.env.UI_INITIATIVE ?? '').trim();
  if (requested && !(requested in initiatives)) {
    throw new Error(
      `Missing initiative '${requested}' in ui_targets.${uiTargetName}.initiatives. ` +
        `Available: ${Object.keys(initiatives).join(', ')}`
    );
  }
  const name = requested || Object.keys(initiatives)[0];
  return name ? initiatives[name] : undefined;
}

function readUiTargetFromSecretFile(): UiTargetSecrets | null {
  const explicitSecretPath = Boolean(process.env.PARI_SECRET_PATH);
  const secretPath = secretFilePath();
  const rawUiTarget = process.env.UI_TARGET ?? '';
  const uiTarget = normalizeUiTargetName(rawUiTarget);

  if (!uiTarget || uiTarget === 'all') {
    secretStatus = `secrets not read: set UI_TARGET to one portal (now '${rawUiTarget}')`;
    return null;
  }

  if (!fs.existsSync(secretPath)) {
    if (!explicitSecretPath) {
      secretStatus = `secrets file not found: ${secretPath}`;
      return null;
    }
    throw new Error(`PARI_SECRET_PATH points to a missing file: ${secretPath}`);
  }

  const raw = fs.readFileSync(secretPath, 'utf8');
  const parsed = JSON.parse(raw) as SecretFile;

  if (!parsed[targetEnv]) {
    throw new Error(
      `Missing environment '${targetEnv}' in ${secretPath}. ` +
        'Set PARI_TARGET_ENV to a valid environment for UI tests.'
    );
  }

  const uiTargets = parsed[targetEnv]?.ui_targets;
  if (!uiTargets || typeof uiTargets !== 'object') {
    throw new Error(`Missing 'ui_targets' under environment '${targetEnv}' in ${secretPath}.`);
  }

  const targetConfig = uiTargets[uiTarget];
  if (!targetConfig || typeof targetConfig !== 'object') {
    throw new Error(`Missing UI target '${uiTarget}' in ${secretPath} for environment '${targetEnv}'.`);
  }

  secretStatus = `read ui_targets.${uiTarget} of '${targetEnv}' from ${secretPath}`;
  return targetConfig;
}

const uiTargetName = normalizeUiTargetName(process.env.UI_TARGET ?? '');

const uiTargetConfig = readUiTargetFromSecretFile();
const uiUser = selectUser(uiTargetConfig);

const UI_TARGET_DEFAULTS: Record<string, UiTargetDefaults> = {
  organization_portal: {
    loginPath: '/accesso'
  },
  merchant_portal: {
    loginPath: '',
    productButtonName: 'Accedi alla piattaforma del',
    dismissButtonName: 'Chiudi',
    landsOnPortal: true
  },
  product_portal: {
    loginPath: ''
  },
  user_portal: {
    loginPath: '',
    loginButtonName: 'Continua sul sito',
    postLoginPath: '/dashboard'
  }
};

function getUiTargetDefaults(targetName: string): UiTargetDefaults {
  return UI_TARGET_DEFAULTS[targetName] ?? {};
}

// Selfcare dev also uses the OneIdentity UAT test IdP.
const DEFAULT_IDP_BUTTON_TESTID = 'idp-button-https://idp.uat.oneid.pagopa.it';

const targetDefaults = getUiTargetDefaults(uiTargetName);

const baseUrl =
  uiTargetConfig?.base_url ?? initiativeUrl(uiTargetConfig) ?? process.env.UI_BASE_URL ?? process.env.BASE_URL ?? '';

export const uiConfig: UiConfig = {
  baseUrl,
  loginPath: uiTargetConfig?.login_path ?? process.env.UI_LOGIN_PATH ?? targetDefaults.loginPath ?? '/accesso',
  postLoginPath:
    uiTargetConfig?.post_login_path ?? process.env.UI_POST_LOGIN_PATH ?? targetDefaults.postLoginPath ?? '',
  postLoginUrl:
    uiTargetConfig?.post_login_url ??
    process.env.UI_POST_LOGIN_URL ??
    targetDefaults.postLoginUrl ??
    (targetDefaults.landsOnPortal ? baseUrl : ''),
  username: uiUser?.username ?? process.env.USER_USERNAME ?? '',
  password: uiUser?.password ?? process.env.USER_PASSWORD ?? '',
  loginButtonTestId: uiTargetConfig?.login_button_testid ?? process.env.UI_LOGIN_BUTTON_TESTID ?? '',
  loginButtonName:
    uiTargetConfig?.login_button_name ?? process.env.UI_LOGIN_BUTTON_NAME ?? targetDefaults.loginButtonName ?? '',
  spidButtonTestId: uiTargetConfig?.spid_button_testid ?? process.env.UI_SPID_BUTTON_TESTID ?? 'spidButton',
  idpButtonTestId: uiTargetConfig?.idp_button_testid ?? process.env.UI_IDP_BUTTON_TESTID ?? DEFAULT_IDP_BUTTON_TESTID,
  usernameLabel: uiTargetConfig?.username_label ?? process.env.UI_USERNAME_LABEL ?? 'Username',
  passwordLabel: uiTargetConfig?.password_label ?? process.env.UI_PASSWORD_LABEL ?? 'Password',
  submitButtonName: uiTargetConfig?.submit_button_name ?? process.env.UI_SUBMIT_BUTTON_NAME ?? 'Accedi',
  consentButtonName: uiTargetConfig?.consent_button_name ?? process.env.UI_CONSENT_BUTTON_NAME ?? 'Do il consenso',
  cookieButtonName: uiTargetConfig?.cookie_button_name ?? process.env.UI_COOKIE_BUTTON_NAME ?? 'Accetta tutti',
  institutionName: process.env.UI_INSTITUTION_NAME ?? uiUser?.name ?? '',
  productButtonName:
    uiTargetConfig?.product_button_name ?? process.env.UI_PRODUCT_BUTTON_NAME ?? targetDefaults.productButtonName ?? '',
  dismissButtonName:
    uiTargetConfig?.dismiss_button_name ?? process.env.UI_DISMISS_BUTTON_NAME ?? targetDefaults.dismissButtonName ?? '',
  enableGenericLoginFallbacks: toBoolean(
    uiTargetConfig?.enable_generic_login_fallbacks ?? process.env.UI_ENABLE_GENERIC_LOGIN_FALLBACKS,
    true
  )
};

function hasBaseUiConfig(): boolean {
  return Boolean(uiConfig.baseUrl);
}

export function hasAuthPrerequisites(): boolean {
  return hasBaseUiConfig() && Boolean(uiConfig.username) && Boolean(uiConfig.password);
}

export function missingAuthEnv(): string[] {
  const missing: string[] = [];
  if (!uiConfig.baseUrl) {
    missing.push('ui_targets.<target>.base_url (or UI_BASE_URL/BASE_URL)');
  }
  if (!uiConfig.username) {
    missing.push('ui_targets.<target>.users.<user>.username (or USER_USERNAME)');
  }
  if (!uiConfig.password) {
    missing.push('ui_targets.<target>.users.<user>.password (or USER_PASSWORD)');
  }
  if (missing.length && secretStatus) {
    missing.push(`(${secretStatus})`);
  }
  return missing;
}
