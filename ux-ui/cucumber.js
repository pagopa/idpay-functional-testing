require('dotenv').config({ path: require('path').join(__dirname, '.env') });

const TARGET_TAGS = require('./targets');

function buildTagExpression() {
  const filters = ['not @ignore'];
  const target = (process.env.UI_TARGET ?? '').trim().toLowerCase();
  if (target && target !== 'all') {
    const tag = TARGET_TAGS[target];
    if (!tag) {
      throw new Error(
        `Unsupported UI_TARGET '${process.env.UI_TARGET}'. Allowed values: all, ${Object.keys(TARGET_TAGS).join(', ')}`
      );
    }
    filters.push(tag);
  }
  if (process.env.UI_TAGS) {
    filters.push(`(${process.env.UI_TAGS})`);
  }
  return filters.join(' and ');
}

const isCi = Boolean(process.env.CI);

const defaultProfile = {
  paths: ['features/**/*.feature'],
  requireModule: ['tsx/cjs'],
  require: ['support/**/*.ts', 'steps/**/*.ts'],
  tags: buildTagExpression(),
  // Only one formatter may write to stdout, otherwise the console stays empty.
  format: [
    './formatters/behave-summary.js',
    ['allure-cucumberjs/reporter', 'test-results/allure-cucumberjs.log'],
    ...(isCi ? [] : [`html:cucumber-report/${(process.env.UI_TARGET || 'all').trim().toLowerCase()}.html`])
  ],
  formatOptions: {
    resultsDir: 'allure-results-ux-ui',
    snippetInterface: 'async-await'
  },
  // One scenario at a time: parallel logins of the same test user close each other's session.
  parallel: 1,
  retry: isCi ? 1 : 0,
  strict: true
};

module.exports = {
  default: defaultProfile
};
