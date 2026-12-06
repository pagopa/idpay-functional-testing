# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: specs/authenticated-session.spec.ts >> UI authenticated session >> reuses authenticated browser context
- Location: tests/ui/specs/authenticated-session.spec.ts:72:3

# Error details

```
Fixture "authenticatedPage" timeout of 180000ms exceeded during setup.
```

# Page snapshot

```yaml
- generic [ref=f16e1]:
  - generic [ref=f16e3]:
    - banner [ref=f16e5]:
      - generic [ref=f16e8]:
        - 'link "Link: vai al sito di PagoPA S.p.A." [ref=f16e9] [cursor=pointer]':
          - /url: https://www.pagopa.it/
          - text: PagoPA S.p.A.
        - generic [ref=f16e10]:
          - button "Manuale operativo" [ref=f16e11] [cursor=pointer]
          - button "Esci" [ref=f16e16] [cursor=pointer]
    - generic [ref=f16e19]:
      - generic [ref=f16e20]:
        - heading "Seleziona il tuo ente" [level=3] [ref=f16e22]
        - paragraph [ref=f16e24]: Se operi per più enti, potrai modificare la tua scelta dopo aver effettuato l’accesso.
      - generic [ref=f16e30]:
        - button "Esercente di test Amministratore" [ref=f16e32] [cursor=pointer]:
          - generic [ref=f16e38]:
            - heading "Esercente di test" [level=6] [ref=f16e39]
            - generic [ref=f16e40]: Amministratore
        - button "Launchpad S.p.A Amministratore" [ref=f16e42] [cursor=pointer]:
          - generic [ref=f16e48]:
            - heading "Launchpad S.p.A" [level=6] [ref=f16e49]
            - generic [ref=f16e50]: Amministratore
        - button "Techpoint Amministratore" [ref=f16e52] [cursor=pointer]:
          - generic [ref=f16e58]:
            - heading "Techpoint" [level=6] [ref=f16e59]
            - generic [ref=f16e60]: Amministratore
      - generic [ref=f16e62]:
        - button "Accedi" [disabled]
    - contentinfo [ref=f16e63]:
      - generic [ref=f16e66]:
        - 'link "PagoPA S.p.A.: vai al sito" [ref=f16e67] [cursor=pointer]':
          - /url: https://www.pagopa.it/
          - img "PagoPA" [ref=f16e68]
        - generic [ref=f16e72]:
          - 'link "Informativa Privacy: vai al link" [ref=f16e73] [cursor=pointer]':
            - /url: https://uat.selfcare.pagopa.it/static/privacy-policy/developer.html
            - text: Informativa Privacy
          - 'link "Diritto alla protezione dei dati personali: vai al link" [ref=f16e74] [cursor=pointer]':
            - /url: https://privacyportal-de.onetrust.com/webform/77f17844-04c3-4969-a11d-462ee77acbe1/9ab6533d-be4a-482e-929a-0d8d2ab29df8
            - text: Diritto alla protezione dei dati personali
          - 'link "Termini e Condizioni: vai al link" [ref=f16e75] [cursor=pointer]':
            - /url: https://uat.selfcare.pagopa.it/auth/termini-di-servizio
            - text: Termini e Condizioni
          - 'link "Accessibilità: vai al link" [ref=f16e76] [cursor=pointer]':
            - /url: https://form.agid.gov.it/view/87f46790-9798-11f0-b583-8b5f76942354
            - text: Accessibilità
          - 'button "Seleziona lingua: Italiano" [ref=f16e78] [cursor=pointer]':
            - generic [ref=f16e79]: Italiano
      - paragraph [ref=f16e84]:
        - strong [ref=f16e85]: PagoPA S.p.A.
        - text: "- Società per azioni - Capitale sociale di euro 1,000,000 interamente versato - Sede legale in Roma, Piazza Colonna 370, CAP 00187 - N. di iscrizione a Registro Imprese di Roma, CF e P.IVA 15376371009"
  - alertdialog "Privacy" [ref=f16e88]:
    - generic [ref=f16e90]:
      - paragraph [ref=f16e93]:
        - text: Questo sito utilizza cookies tecnici, nonché cookies analitici di terze parti; l’Utente può accettare o rifiutare l’utilizzo dei cookies attraverso le funzionalità di questo banner, in modalità semplificata con i pulsanti "Accetta tutti" e "Rifiuta tutti" o andando nella sezione "scopri di più". La chiusura del banner mediante selezione dell’apposito comando contraddistinto dalla X, in alto a destra, e la selezione del pulsante "Rifiuta tutti" comportano il permanere delle impostazioni di default e dunque la continuazione della navigazione in assenza di cookies o altri strumenti di tracciamento diversi da quelli strettamente necessari.
        - link "Maggiori informazioni sulla tua privacy" [ref=f16e94] [cursor=pointer]:
          - /url: https://www.pagopa.it/it/privacy-policy
          - text: Privacy Policy
      - generic [ref=f16e96]:
        - button "Scopri di più" [ref=f16e97] [cursor=pointer]
        - button "Rifiuta tutti" [ref=f16e98] [cursor=pointer]
        - button "Accetta tutti" [ref=f16e99] [cursor=pointer]
    - button "Chiudi" [ref=f16e101] [cursor=pointer]
```

# Test source

```ts
  1  | import { test as base, Page } from '@playwright/test';
  2  | import * as fs from 'fs';
  3  | import * as crypto from 'crypto';
  4  | import path = require('path');
  5  | 
  6  | import { performOneIdentityLogin } from '../helpers/oneidentity';
  7  | import { hasAuthPrerequisites, missingAuthEnv, uiConfig } from '../utils';
  8  | 
  9  | const AUTH_DIR = path.join('playwright', '.auth');
  10 | const AUTH_SETUP_TIMEOUT_MS = 180000;
  11 | 
  12 | type AuthFixtures = {
  13 |   authenticatedPage: Page;
  14 | };
  15 | 
  16 | function toFileSafeSegment(value: string, fallback: string): string {
  17 |   const normalized = value
  18 |     .trim()
  19 |     .toLowerCase()
  20 |     .replace(/[^a-z0-9._-]+/g, '-')
  21 |     .replace(/-+/g, '-')
  22 |     .replace(/^-|-$/g, '');
  23 |   return normalized || fallback;
  24 | }
  25 | 
  26 | function resolveAuthFile(browserName: string, workerIndex: number): string {
  27 |   const targetSegment = toFileSafeSegment(process.env.UI_TARGET ?? 'default-target', 'default-target');
  28 |   const userSegment = toFileSafeSegment(uiConfig.username ?? 'default-user', 'default-user');
  29 |   const scopeMaterial = [
  30 |     process.env.PARI_TARGET_ENV ?? '',
  31 |     process.env.UI_TARGET ?? '',
  32 |     uiConfig.baseUrl,
  33 |     uiConfig.username,
  34 |     uiConfig.postLoginUrl ?? '',
  35 |     uiConfig.postLoginPath ?? ''
  36 |   ].join('|');
  37 |   const scopeHash = crypto.createHash('sha256').update(scopeMaterial).digest('hex').slice(0, 12);
  38 |   return path.join(AUTH_DIR, `user-${browserName}-w${workerIndex}-${targetSegment}-${userSegment}-${scopeHash}.json`);
  39 | }
  40 | 
> 41 | export const test = base.extend<AuthFixtures>({
     |                          ^ Fixture "authenticatedPage" timeout of 180000ms exceeded during setup.
  42 |   authenticatedPage: [
  43 |     async ({ browser, browserName }, use, testInfo) => {
  44 |       if (!hasAuthPrerequisites()) {
  45 |         throw new Error(`Missing auth configuration: ${missingAuthEnv().join(', ')}`);
  46 |       }
  47 | 
  48 |       const authFile = resolveAuthFile(browserName, testInfo.workerIndex);
  49 |       const authDebugDir = path.join('test-results', 'auth-debug');
  50 | 
  51 |       fs.mkdirSync(path.dirname(authFile), { recursive: true });
  52 | 
  53 |       if (!fs.existsSync(authFile)) {
  54 |         const setupContext = await browser.newContext();
  55 |         const setupPage = await setupContext.newPage();
  56 |         await performOneIdentityLogin(setupPage, uiConfig, authDebugDir);
  57 |         await setupContext.storageState({ path: authFile });
  58 |         await setupContext.close();
  59 |       }
  60 | 
  61 |       const authContext = await browser.newContext({ storageState: authFile });
  62 |       const authPage = await authContext.newPage();
  63 | 
  64 |       await use(authPage);
  65 |       await authContext.close();
  66 |     },
  67 |     { timeout: AUTH_SETUP_TIMEOUT_MS }
  68 |   ]
  69 | });
  70 | 
  71 | 
```