import { targetEnv, uiConfig } from '../utils';

export function escapeRegex(value: string): string {
  return value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

export function buildAbsolutePathUrl(baseUrl: string, relativePath: string): string {
  if (/^https?:\/\//i.test(relativePath)) {
    return relativePath;
  }

  const trimmedBase = baseUrl.replace(/\/+$/, '');
  const normalizedPath = relativePath.startsWith('/') ? relativePath : `/${relativePath}`;

  if (relativePath.startsWith('/')) {
    const parsedBase = new URL(baseUrl);
    const basePath = parsedBase.pathname.replace(/\/+$/, '');

    if (normalizedPath === basePath || normalizedPath.startsWith(`${basePath}/`)) {
      return `${parsedBase.origin}${normalizedPath}`;
    }
  }

  return `${trimmedBase}${normalizedPath}`;
}

function missingDestinationError(): Error {
  return new Error(
    `Missing authenticated destination for portal base URL '${uiConfig.baseUrl}'. Set post_login_path or post_login_url for this target in secrets.`
  );
}

export function buildExpectedAuthenticatedUrlRegex(): RegExp {
  if (uiConfig.postLoginUrl) {
    return new RegExp(`^${escapeRegex(uiConfig.postLoginUrl)}`);
  }

  if (uiConfig.postLoginPath) {
    return new RegExp(`^${escapeRegex(buildAbsolutePathUrl(uiConfig.baseUrl, uiConfig.postLoginPath))}`);
  }

  if (/pari\.pagopa\.it/.test(uiConfig.baseUrl)) {
    throw missingDestinationError();
  }

  return /selfcare\.pagopa\.it\/dashboard(?:\/|[?#].*)?$/;
}

export function resolveAuthenticatedEntryUrl(): string {
  if (uiConfig.postLoginUrl) {
    return uiConfig.postLoginUrl;
  }

  if (uiConfig.postLoginPath) {
    return buildAbsolutePathUrl(uiConfig.baseUrl, uiConfig.postLoginPath);
  }

  if (/pari\.pagopa\.it/.test(uiConfig.baseUrl)) {
    throw missingDestinationError();
  }

  const selfcareEnv = targetEnv.toLowerCase() === 'dev' ? 'dev' : 'uat';
  return `https://${selfcareEnv}.selfcare.pagopa.it/dashboard`;
}
