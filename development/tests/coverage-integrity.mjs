import test from 'node:test';
import assert from 'node:assert/strict';
import { execFile } from 'node:child_process';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { promisify } from 'node:util';

const root = process.env.AFF_PACKAGE_ROOT ?? fileURLToPath(new URL('../../ai-friendly-audit/', import.meta.url));
const load = (name) => import(pathToFileURL(path.join(root, 'scripts/lib', `${name}.mjs`)));
const { readCatalog } = await load('io');
const { calculateCoverage, validateAudit } = await load('validation');
const { renderReport } = await load('report');
const empty = JSON.parse(await fs.readFile(new URL('../fixtures/empty-audit.json', import.meta.url), 'utf8'));
const titleRule = (await readCatalog()).rules.find((rule) => rule.id === 'AFF-SEM-004');
const catalog = { rules: [titleRule], owner_requirements: [] };
const route = 'https://example.com/title';
const stateId = 'state-title';
const task = 'Verify the initial HTML document title.';
const sourceFile = 'fixtures/public-title.html';
const checkId = 'check-title';
const finished = '2026-11-22T23:01:00Z';

function scopeItem(kind, identifier, evidenceId) {
  return {
    kind,
    identifier,
    disposition: 'assessed',
    reason: 'The linked synthetic observation covers this entry.',
    evidence_ids: [evidenceId]
  };
}

function completeAudit() {
  const audit = structuredClone(empty);
  Object.assign(audit.run, {
    mode: 'limited-browser',
    target_url: route,
    status: 'completed',
    completed_at: finished
  });
  Object.assign(audit.scope, {
    planned_routes: [route],
    planned_states: [stateId],
    planned_files: [sourceFile],
    priority_tasks: [task],
    coverage_inventory: {
      kind: 'audit',
      basis: 'The synthetic engagement authorizes one known public route, its initial document, and the HTML title check.',
      enumeration_complete: true,
      items: [
        scopeItem('route', route, 'evidence-response'),
        scopeItem('state', stateId, 'evidence-response'),
        scopeItem('task', task, 'evidence-task'),
        scopeItem('file', sourceFile, 'evidence-source'),
        scopeItem('check', checkId, 'evidence-response')
      ]
    }
  });
  audit.capabilities.capabilities.initial_response = {
    status: 'available',
    reason: 'The synthetic response fixture contains the complete initial document.'
  };
  audit.states = [{
    id: stateId,
    url: route,
    origin: 'https://example.com',
    captured_at: audit.run.started_at,
    session_scope: 'observed_anonymously',
    viewport: { width: null, height: null },
    representation: 'synthetic_initial_html',
    baseline: true,
    notes: ['Synthetic public document state.']
  }];
  const evidence = {
    run_id: audit.run.id,
    state_id: stateId,
    timestamp: audit.run.started_at,
    representation: 'synthetic_initial_html',
    evidence_scope: 'frontend_verifiable',
    test_context: audit.run.test_context,
    sanitized_url: route,
    sanitized: true,
    sanitization: { method: 'Synthetic evidence only.', reviewed: true, limitations: [] },
    collector: audit.run.collector,
    artifact_path: null,
    sha256: null,
    limitations: []
  };
  audit.evidence = [
    {
      ...evidence,
      id: 'evidence-response',
      sequence: 0,
      channel: 'http_response',
      summary: 'The complete synthetic initial document was returned as HTML.',
      observed_data: { status: 200, complete: true, headers: { 'content-type': 'text/html' } }
    },
    {
      ...evidence,
      id: 'evidence-source',
      sequence: 1,
      channel: 'source',
      summary: `The complete synthetic source file ${sourceFile} contains the title Fixture catalogue.`,
      observed_data: {
        title: 'Fixture catalogue',
        coverage_observation: { kind: 'file', identifier: sourceFile, complete: true }
      }
    },
    {
      ...evidence,
      id: 'evidence-task',
      sequence: 2,
      channel: 'observation',
      summary: 'The synthetic title verification task was completed across the declared route and source.',
      observed_data: { coverage_observation: { kind: 'task', identifier: task, complete: true } }
    },
    {
      ...evidence,
      id: 'evidence-scope',
      sequence: 3,
      channel: 'observation',
      summary: 'Scope review established that the synthetic engagement contains only the initial-title check and excludes all unrelated guide requirements.'
    }
  ];
  audit.checks = [{
    id: checkId,
    rule_id: titleRule.id,
    rule_version: titleRule.version,
    state_id: stateId,
    profile: titleRule.profiles[0],
    outcome: 'passed',
    reason_code: null,
    reason: 'The complete synthetic document head was inspected.',
    target: route,
    expected: titleRule.expected_result,
    observed: 'The title Fixture catalogue was recorded.',
    evidence_ids: ['evidence-response', 'evidence-source'],
    evidence_scope: titleRule.evidence_scope,
    test_context: audit.run.test_context
  }];
  for (const row of audit.guide_coverage) {
    if (titleRule.guide_checklist_ids.includes(row.checklist_id)) {
      Object.assign(row, {
        applicability: 'applicable',
        disposition: 'frontend_assessed',
        rule_ids: [titleRule.id],
        check_ids: [checkId],
        evidence_ids: ['evidence-response', 'evidence-source'],
        reason: audit.checks[0].reason
      });
    } else {
      Object.assign(row, {
        applicability: 'inapplicable',
        disposition: 'inapplicable',
        evidence_ids: ['evidence-scope'],
        reason: 'The independently recorded synthetic scope contains no matching requirement.'
      });
    }
  }
  audit.coverage = calculateCoverage(audit);
  return audit;
}

function reportTitle(audit) {
  return renderReport(audit).split('\n', 1)[0];
}

test('completion requires an explicit audit inventory, while a fully evidenced scope can complete', async () => {
  const audit = completeAudit();
  assert.deepEqual(await validateAudit(audit, { catalog }), []);
  assert.equal(reportTitle(audit), '# AI-friendly frontend audit');

  const emptyClaim = structuredClone(empty);
  Object.assign(emptyClaim.run, { status: 'completed', completed_at: finished });
  assert((await validateAudit(emptyClaim, { catalog })).length > 0);
  assert.equal(reportTitle(emptyClaim), '# AI-friendly audit coverage record');

  delete audit.scope.coverage_inventory;
  assert((await validateAudit(audit, { catalog })).length > 0);
  assert.equal(reportTitle(audit), '# AI-friendly audit coverage record');
});

test('a closed inventory cannot hide omitted routes, states, tasks, files, or checks', async () => {
  for (const [kind, identifier] of [
    ['route', route],
    ['state', stateId],
    ['task', task],
    ['file', sourceFile],
    ['check', checkId]
  ]) {
    const audit = completeAudit();
    const inventory = audit.scope.coverage_inventory;
    inventory.items = inventory.items.filter((item) => item.kind !== kind);
    const errors = await validateAudit(audit, { catalog });
    assert(errors.length > 0, `Omitting ${kind} ${identifier} still validated.`);
    assert.equal(reportTitle(audit), '# AI-friendly audit coverage record');
  }
});

test('a route cannot count as assessed by reusing another route’s evidence', async () => {
  const audit = completeAudit();
  const otherRoute = 'https://example.com/terms';
  audit.scope.planned_routes.push(otherRoute);
  audit.scope.coverage_inventory.items.push(scopeItem('route', otherRoute, 'evidence-response'));
  const errors = await validateAudit(audit, { catalog });
  assert(errors.some((error) => error === `Audit completeness: route ${otherRoute} lacks evidence for that route.`));
  assert.equal(reportTitle(audit), '# AI-friendly audit coverage record');
});

test('assessed files and tasks require their own complete observations', async () => {
  const incomplete = completeAudit();
  incomplete.evidence.find((entry) => entry.id === 'evidence-source').observed_data.coverage_observation.complete = false;
  const incompleteErrors = await validateAudit(incomplete, { catalog });
  assert(incompleteErrors.some((error) => error.includes(sourceFile)));
  assert.equal(reportTitle(incomplete), '# AI-friendly audit coverage record');

  const unrelated = completeAudit();
  unrelated.scope.coverage_inventory.items.find((item) => item.kind === 'task').evidence_ids = ['evidence-source'];
  const unrelatedErrors = await validateAudit(unrelated, { catalog });
  assert(unrelatedErrors.some((error) => error.includes(task)));
  assert.equal(reportTitle(unrelated), '# AI-friendly audit coverage record');
});

test('unexplained guide exclusions cannot turn a narrowed sample into a completed audit', async () => {
  const audit = completeAudit();
  for (const row of audit.guide_coverage) {
    if (row.applicability === 'inapplicable') {
      row.reason = 'Not selected for the sample.';
      delete row.evidence_ids;
    }
  }
  assert((await validateAudit(audit, { catalog })).length > 0);
  assert.equal(reportTitle(audit), '# AI-friendly audit coverage record');

  const excluded = structuredClone(empty);
  Object.assign(excluded.run, { status: 'completed', completed_at: finished });
  for (const row of excluded.guide_coverage) {
    Object.assign(row, { applicability: 'inapplicable', disposition: 'inapplicable', reason: 'Not selected for the sample.' });
  }
  excluded.coverage = calculateCoverage(excluded);
  assert((await validateAudit(excluded, { catalog })).length > 0);
  assert.equal(reportTitle(excluded), '# AI-friendly audit coverage record');
});

test('an explicitly incomplete HTTP response cannot support a full-document check', async () => {
  const audit = completeAudit();
  audit.run.status = 'partial';
  assert.deepEqual(await validateAudit(audit, { catalog }), []);
  audit.evidence[0].observed_data.complete = false;
  const errors = await validateAudit(audit, { catalog });
  assert(errors.some((error) => error.includes(checkId) && /incomplete HTTP/i.test(error)));
});

test('a user-authorized scoped review keeps a review title and cannot claim audit completion', async () => {
  const review = completeAudit();
  review.scope.coverage_inventory.kind = 'review';
  assert((await validateAudit(review, { catalog })).length > 0);
  assert.equal(reportTitle(review), '# AI-friendly scoped frontend review');
  review.run.status = 'partial';
  assert.deepEqual(await validateAudit(review, { catalog }), []);
});

test('a recorded failed check cannot disappear from a completed audit’s findings', async () => {
  const audit = completeAudit();
  audit.checks[0].outcome = 'failed';
  audit.coverage = calculateCoverage(audit);
  const errors = await validateAudit(audit, { catalog });
  assert(errors.some((error) => /failed check.*missing from the findings/i.test(error)));
  assert.equal(reportTitle(audit), '# AI-friendly audit coverage record');
});

test('blocked files appear before findings, and valid partial records report incomplete status in the CLI', async (t) => {
  const audit = structuredClone(empty);
  Object.assign(audit.run, { status: 'partial', completed_at: finished });
  audit.scope.planned_files = [sourceFile];
  const fileItem = {
    kind: 'file',
    identifier: sourceFile,
    disposition: 'blocked',
    reason: 'The host could not read the last two pages.',
    evidence_ids: []
  };
  audit.scope.coverage_inventory = {
    kind: 'audit',
    basis: 'The synthetic scope was enumerated before inspection.',
    enumeration_complete: true,
    items: [
      fileItem,
      ...audit.scope.planned_routes.map((url) => ({
        kind: 'route', identifier: url, disposition: 'pending', reason: 'Review has not started.', evidence_ids: []
      })),
      ...audit.scope.priority_tasks.map((name) => ({
        kind: 'task', identifier: name, disposition: 'pending', reason: 'Review has not started.', evidence_ids: []
      }))
    ]
  };
  audit.coverage = calculateCoverage(audit);
  assert.deepEqual(await validateAudit(audit), []);
  const report = renderReport(audit);
  assert.equal(reportTitle(audit), '# AI-friendly audit coverage record');
  const gapAt = report.indexOf(fileItem.reason);
  const findingsAt = report.indexOf('## 2. Barriers');
  assert(gapAt >= 0 && findingsAt > gapAt, 'The blocked file should be visible before findings.');
  assert(report.slice(0, findingsAt).includes(sourceFile));

  const directory = await fs.mkdtemp(path.join(os.tmpdir(), 'aff-coverage-'));
  t.after(() => fs.rm(directory, { recursive: true, force: true }));
  const input = path.join(directory, 'audit.json');
  await fs.writeFile(input, JSON.stringify(audit));
  const { stdout } = await promisify(execFile)(process.execPath, [
    path.join(root, 'scripts', 'audit.mjs'), 'validate', '--input', input
  ]);
  const result = JSON.parse(stdout);
  assert.equal(result.valid, true);
  assert.equal(result.audit_complete, false);
});

test('legacy completion claims are explicitly downgraded when a report is regenerated', async (t) => {
  const directory = await fs.realpath(await fs.mkdtemp(path.join(os.tmpdir(), 'aff-legacy-coverage-')));
  t.after(() => fs.rm(directory, { recursive: true, force: true }));
  const input = path.join(directory, 'legacy.json');
  const output = path.join(directory, 'recovered');
  const legacy = structuredClone(empty);
  Object.assign(legacy.run, { status: 'completed', completed_at: finished });
  const original = JSON.stringify(legacy);
  await fs.writeFile(input, original);
  const cli = path.join(root, 'scripts', 'audit.mjs');
  const command = (args) => promisify(execFile)(process.execPath, [cli, ...args]);

  await assert.rejects(command(['validate', '--input', input]), /completion requires a scope coverage inventory/i);
  await command(['report', '--input', input, '--out', output]);
  const recovered = JSON.parse(await fs.readFile(path.join(output, 'audit.json'), 'utf8'));
  assert.equal(recovered.run.status, 'partial');
  assert(recovered.limitations.some((line) => /completed status.*scope inventory/i.test(line)));
  const { stdout } = await command(['validate', '--input', output]);
  assert.equal(JSON.parse(stdout).audit_complete, false);
  assert.equal(await fs.readFile(input, 'utf8'), original);
});
