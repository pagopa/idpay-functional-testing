const { formatterHelpers, ProgressFormatter } = require('@cucumber/cucumber');

const emptyCounts = () => ({ passed: 0, failed: 0, skipped: 0, undefined: 0 });

function bucket(status) {
  if (status === 'PASSED') return 'passed';
  if (status === 'UNDEFINED') return 'undefined';
  if (['SKIPPED', 'PENDING', 'UNKNOWN'].includes(status)) return 'skipped';
  return 'failed';
}

function line(name, counts, withUndefined = false) {
  const plural = counts.passed === 1 ? name : `${name}s`;
  const parts = [`${counts.passed} ${plural} passed`, `${counts.failed} failed`, `${counts.skipped} skipped`];
  if (withUndefined) parts.push(`${counts.undefined} undefined`);
  return `${parts.join(', ')}\n`;
}

function scenarioLine(attempt) {
  const [scenarioId, exampleRowId] = attempt.pickle.astNodeIds;
  const children = attempt.gherkinDocument.feature?.children ?? [];
  const scenarios = children.flatMap((child) => (child.rule ? child.rule.children : [child])).map((c) => c.scenario);
  const scenario = scenarios.find((item) => item?.id === scenarioId);
  const row = scenario?.examples.flatMap((examples) => examples.tableBody).find((item) => item.id === exampleRowId);
  return (row ?? scenario)?.location.line ?? '?';
}

/** Drops the stack and the query of login URLs that carry OAuth parameters (client_id, state, nonce). */
function withoutStack(message = '') {
  return message
    .split('\n')
    .filter((text) => !/^\s+at /.test(text))
    .join('\n')
    .replace(/(https?:\/\/[^\s"?]+)\?(?=[^\s"]*\b(?:state|nonce|client_id)=)[^\s"]*/g, '$1?…')
    .trim();
}

/** Progress dots, failed scenarios and a summary like behave: features, scenarios and steps, no hooks. */
class BehaveSummaryFormatter extends ProgressFormatter {
  static documentation = 'Progress dots, failed scenarios and a behave-like summary';

  constructor(options) {
    super(options);
    const hooks = new Map();
    const started = new Map();
    this.failedRunHooks = [];
    options.eventBroadcaster.on('envelope', (envelope) => {
      if (envelope.hook) {
        hooks.set(envelope.hook.id, envelope.hook);
      } else if (envelope.testRunHookStarted) {
        started.set(envelope.testRunHookStarted.id, envelope.testRunHookStarted.hookId);
      } else if (envelope.testRunHookFinished?.result.status === 'FAILED') {
        const hook = hooks.get(started.get(envelope.testRunHookFinished.testRunHookStartedId));
        const where = hook?.sourceReference?.uri
          ? ` # ${hook.sourceReference.uri}:${hook.sourceReference.location?.line}`
          : '';
        const name = hook?.type === 'AFTER_TEST_RUN' ? 'AfterAll' : 'BeforeAll';
        this.failedRunHooks.push(`${name}${where}\n${envelope.testRunHookFinished.result.message ?? ''}`);
      }
    });
  }

  logSummary() {
    if (this.failedRunHooks.length) {
      this.log(`Failed hooks:\n\n${this.failedRunHooks.map((text, i) => `  ${i + 1}) ${text}`).join('\n\n')}\n\n`);
    }
    const attempts = this.eventDataCollector.getTestCaseAttempts().filter((attempt) => !attempt.willBeRetried);
    const failures = attempts.filter((attempt) => formatterHelpers.isFailure(attempt.worstTestStepResult, false));
    if (failures.length) {
      this.log('Failing scenarios:\n');
      for (const attempt of failures) {
        this.log(`\n  ${attempt.gherkinDocument.uri}:${scenarioLine(attempt)}  ${attempt.pickle.name}\n`);
        for (const testStep of attempt.testCase.testSteps) {
          const result = attempt.stepResults[testStep.id];
          if (testStep.pickleStepId && result?.status === 'FAILED') {
            const step = attempt.pickle.steps.find((item) => item.id === testStep.pickleStepId);
            const message = withoutStack(result.message).replace(/\n/g, '\n      ');
            this.log(`    Failed step: ${step?.text}\n      ${message}\n`);
          }
        }
      }
      this.log('\n');
    }

    const features = new Map();
    const scenarios = emptyCounts();
    const steps = emptyCounts();
    for (const attempt of attempts) {
      const status = bucket(attempt.worstTestStepResult.status);
      scenarios[status]++;
      const uri = attempt.gherkinDocument.uri;
      const worst = features.get(uri);
      if (worst !== 'failed' && (status !== 'passed' || worst === undefined)) {
        features.set(uri, status === 'undefined' ? 'failed' : status === 'skipped' && worst ? worst : status);
      }
      for (const testStep of attempt.testCase.testSteps) {
        if (testStep.pickleStepId) {
          steps[bucket(attempt.stepResults[testStep.id]?.status ?? 'SKIPPED')]++;
        }
      }
    }
    const featureCounts = emptyCounts();
    features.forEach((status) => featureCounts[status]++);

    this.log(`\n${line('feature', featureCounts)}${line('scenario', scenarios)}${line('step', steps, true)}`);
  }
}

module.exports = BehaveSummaryFormatter;
