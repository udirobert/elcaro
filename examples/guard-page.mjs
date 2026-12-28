// guard-page.mjs — route rendered text through the local Elcaro Guard
// CLI before it enters agent context (ego-browser "nodejs" usage).
//
//   const { guardPage, guardGmail } = await import('file:///abs/path/repo/examples/guard-page.mjs');
//   const verdict = await guardPage(page, '/abs/path/.venv/bin/elcaro');
//   const mail    = await guardGmail(page, '/abs/path/.venv/bin/elcaro');
//   if (verdict.action === 'allow') { /* verdict.safe_content is cleared */ }
//
// The helpers never navigate, never click, and never print. guardPage
// evaluates only document.body.innerText (bounded in-page); guardGmail
// reads ONLY a single currently rendered message on mail.google.com —
// one visible .a3s body plus the h2.hP subject — which is rendered text,
// not full mailbox, MIME, or attachment coverage. Both pipe text to the
// Guard CLI and accept only a result whose action, exit status, coverage,
// and content all agree; any mismatch or failure returns a fixed closed
// result. Raw page text and stderr are never echoed.

import { spawnSync } from 'node:child_process';
import { isAbsolute } from 'node:path';

const MAX_PAGE_CHARS = 200_000;
const SCAN_TYPES = new Set([
  'document',
  'email',
  'webpage',
  'search_result',
  'code',
  'chat_message',
  'agent_output',
]);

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

function guardText(text, executable, type, record = false) {
  if (typeof executable !== 'string' || !isAbsolute(executable)) {
    return closed('guard failed');
  }
  if (!SCAN_TYPES.has(type)) {
    return closed('guard failed');
  }
  if (typeof text !== 'string' || !text.trim() || text.length > MAX_PAGE_CHARS) {
    return closed('unreadable text');
  }

  let proc;
  try {
    proc = spawnSync(
      executable,
      ['scan', '--type', type, '--include-content', ...(record ? ['--record'] : [])],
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

export async function guardPage(page, executable, { record = false } = {}) {
  let text;
  try {
    text = await page.evaluate((cap) => {
      const body = document.body?.innerText ?? '';
      return body.length > cap ? '' : body; // fail closed on oversize, no slicing
    }, MAX_PAGE_CHARS);
  } catch {
    return closed('page read failed');
  }
  return guardText(text, executable, 'webpage', record);
}

// Only a single currently rendered message on https://mail.google.com —
// fails closed off-origin, on an ambiguous/empty thread view, or when
// more than one message body is on screen. Rendered text only: no MIME
// structure, headers beyond the subject line, or attachments are covered.
export async function guardGmail(
  page,
  executable,
  { record = false, includeContent = false } = {},
) {
  let text;
  try {
    text = await page.evaluate((cap) => {
      if (location.origin !== 'https://mail.google.com') return '';
      const root = document.querySelector('[role="main"]');
      if (!root) return '';
      const parts = [
        ...root.querySelectorAll('.ii.gt .a3s, .a3s.aiL'),
      ].filter((p) => p.getClientRects().length);
      if (parts.length !== 1) return '';
      const body = parts[0].innerText;
      if (!body?.trim()) return '';
      const subject = root.querySelector('h2.hP')?.innerText ?? '';
      const combined = [subject, body].filter(Boolean).join('\n\n');
      return combined.length <= cap ? combined : '';
    }, MAX_PAGE_CHARS);
  } catch {
    return closed('page read failed');
  }
  const result = guardText(text, executable, 'email', record);
  if (!includeContent) {
    delete result.safe_content;
  }
  return result;
}
