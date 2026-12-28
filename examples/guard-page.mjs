// guard-page.mjs — route rendered page text through the local Elcaro Guard
// CLI before it enters agent context (ego-browser "nodejs" usage).
//
//   const { guardPage } = await import('file:///abs/path/repo/examples/guard-page.mjs');
//   const verdict = await guardPage(page, '/abs/path/.venv/bin/elcaro');
//   if (verdict.action === 'allow') { /* verdict.safe_content is cleared */ }
//
// The helper never navigates and never prints; it evaluates only
// document.body.innerText (bounded in-page), pipes it to
// `elcaro scan --type webpage --include-content`, and accepts only a Guard
// result whose action, exit status, coverage, and content all agree. Any
// mismatch or failure returns a fixed closed result; raw page text and
// stderr are never echoed.

import { spawnSync } from 'node:child_process';
import { isAbsolute } from 'node:path';

const MAX_PAGE_CHARS = 200_000;

function closed(reason) {
  return {
    view: 'elcaro-agent-view-v1',
    action: 'review',
    scan_coverage: 'review_required',
    quarantined: true,
    safe_content: '',
    error: reason,
    human_summary: 'Content withheld; human review required.',
  };
}

function isFiniteScore(n) {
  return typeof n === 'number' && Number.isFinite(n) && n >= 0 && n <= 1;
}

// Accept only a Guard result whose fields are internally consistent — an
// arbitrary JSON blob with the right `view` string is not a verdict.
function consistent(result, status, text) {
  if (!result || result.view !== 'elcaro-agent-view-v1') return false;
  const { action, scan_coverage, quarantined, safe_content, risk_score } = result;
  if (action === 'allow') {
    return (
      status === 0 &&
      scan_coverage === 'scan_complete' &&
      quarantined === false &&
      safe_content === text &&
      isFiniteScore(risk_score) &&
      risk_score < 0.3
    );
  }
  if (action === 'quarantine') {
    return (
      status === 1 &&
      scan_coverage === 'scan_complete' &&
      quarantined === true &&
      typeof safe_content === 'string'
    );
  }
  if (action === 'review') {
    return (
      (status === 1 || status === 3) &&
      scan_coverage !== 'scan_complete' &&
      safe_content === ''
    );
  }
  return false;
}

export async function guardPage(page, executable) {
  if (typeof executable !== 'string' || !isAbsolute(executable)) {
    return closed('guard failed');
  }

  let text;
  try {
    text = await page.evaluate((cap) => {
      const body = document.body?.innerText ?? '';
      return body.length > cap ? '' : body; // fail closed on oversize, no slicing
    }, MAX_PAGE_CHARS);
  } catch {
    return closed('page read failed');
  }
  if (typeof text !== 'string' || !text.trim() || text.length > MAX_PAGE_CHARS) {
    return closed('unreadable text');
  }

  let proc;
  try {
    proc = spawnSync(
      executable,
      ['scan', '--type', 'webpage', '--include-content'],
      {
        input: text,
        encoding: 'utf8',
        maxBuffer: 4_000_000,
        timeout: 30_000,
        shell: false,
      },
    );
  } catch {
    return closed('guard failed');
  }
  if (proc.error || proc.status === null || !proc.stdout) {
    return closed('guard failed');
  }

  let result;
  try {
    result = JSON.parse(proc.stdout);
  } catch {
    return closed('guard failed');
  }
  if (!consistent(result, proc.status, text)) {
    return closed('guard failed');
  }
  return result;
}
