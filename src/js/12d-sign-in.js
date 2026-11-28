/* ---------- on the home computer, from another device: sign in with a code sent by email ----------
   No passwords. The server emails a six-digit code to an address on its list (server/app/sign_in.py)
   and keeps the browser signed in with a cookie. The Mac itself never needs this. */
const signIn = { step: 'email', email: '', busy: false, err: '', note: '' };
const failText = e => e.code === 'offline' ? "Can't reach the home computer. Check that it is on." : e.detail || 'That did not work. Try again.';
async function requestCode(email) {             // the email step and "Send a new code" both ask the server for a code
  Object.assign(signIn, { busy: true, err: '', note: '', email });
  render();
  let ok = false;
  try { await api('POST', '/api/auth/start', { email }); ok = true; }
  catch (e) { signIn.err = failText(e); }
  signIn.busy = false;
  return ok;
}
async function askForCode(ev) {
  ev.preventDefault();
  const email = $('si-email').value.trim();
  if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) { signIn.err = 'Write the whole email address, like name@example.com.'; render(); return; }
  if (await requestCode(email)) signIn.step = 'code';
  render();
}
async function resendCode() {
  if (await requestCode(signIn.email)) signIn.note = 'New code sent. Use the newest one.';
  render();
}
async function sendCode(ev) {
  ev.preventDefault();
  const code = $('si-code').value.replace(/\s/g, '');
  if (!/^\d{6}$/.test(code)) { Object.assign(signIn, { err: 'The code is 6 numbers.', note: '' }); render(); return; }
  Object.assign(signIn, { busy: true, err: '', note: '' });
  render();
  try { await api('POST', '/api/auth/verify', { email: signIn.email, code }); location.replace(location.pathname + '#home'); location.reload(); return; }
  catch (e) { signIn.err = failText(e); }
  signIn.busy = false; render();
}
async function signOut() {
  await flushLocal();
  await api('POST', '/api/auth/sign-out').catch(() => {});
  try { for (const k of Object.keys(localStorage)) if (k.startsWith('mct-')) localStorage.removeItem(k); } catch (e) {}   // this device keeps nothing of the family's
  location.replace(location.pathname);
}

const PERK_ICONS = {            // small pictures for the list on the sign-in page, drawn in the page's own colors
  level: () => sv('svg', { viewBox: '0 0 24 24', 'aria-hidden': 'true' },
    sv('polygon', { points: '2,21 9,8 13,14 16,10 22,21', fill: 'var(--pine)' }), sv('polygon', { points: '9,8 11,11.5 7,11.5', fill: '#fff' })),
  tutor: () => sv('svg', { viewBox: '0 0 24 24', 'aria-hidden': 'true' },
    sv('path', { d: 'M3 5h18v11H10l-5 4v-4H3z', fill: 'var(--sun)' }), sv('circle', { cx: 8, cy: 10.5, r: 1.3, fill: '#fff' }),
    sv('circle', { cx: 12, cy: 10.5, r: 1.3, fill: '#fff' }), sv('circle', { cx: 16, cy: 10.5, r: 1.3, fill: '#fff' })),
  clock: () => sv('svg', { viewBox: '0 0 24 24', 'aria-hidden': 'true' },
    sv('circle', { cx: 12, cy: 13, r: 9, fill: 'var(--ink)' }), sv('path', { d: 'M12 8v5l3 2', stroke: '#fff', 'stroke-width': 2, fill: 'none', 'stroke-linecap': 'round' }),
    sv('rect', { x: 10, y: 1, width: 4, height: 3, fill: 'var(--ink)' })),
};
function signInHero() {        // the header's sky and mountains, bigger, with what PuzzlePeak is
  const pic = sel => { const n = document.querySelector('.top ' + sel); return n ? n.cloneNode(true) : null; };
  return h('section', { class: 'signin-hero' }, pic('.range'),
    h('p', { class: 'signin-name' }, pic('.logo'), 'PuzzlePeak'),
    h('p', { class: 'signin-tag' }, 'Contest practice for Math Kangaroo, MOEMS and IMC.'));
}
function signInPerks() {
  const perk = (icon, text) => h('li', null, PERK_ICONS[icon](), text);
  return h('ul', { class: 'perks' }, perk('level', 'New puzzles at the right level'),
    perk('tutor', 'Hints from a tutor, never the answer first'), perk('clock', 'Timed mock tests'));
}
function viewSignIn() {
  const err = signIn.err ? h('p', { class: 'err', role: 'alert' }, signIn.err) : null;
  const note = signIn.note ? h('p', { class: 'ok-note', role: 'status' }, signIn.note) : null;
  const help = h('p', { class: 'muted small' }, 'No email? Look in spam, or ask the person who set up PuzzlePeak to add your address.');
  let card;
  if (signIn.step === 'code') {
    card = h('form', { class: 'sheet signin-card', onsubmit: sendCode, novalidate: true },
      h('p', { class: 'step' }, 'Step 2 of 2 · The code'),
      h('h2', null, 'Check your email'),
      h('p', null, 'Sent to ', h('strong', null, signIn.email), '. It works for 10 minutes.'),
      h('div', { class: 'field' }, h('label', { for: 'si-code' }, 'Code'),
        h('input', { type: 'text', id: 'si-code', inputmode: 'numeric', autocomplete: 'one-time-code', maxlength: 7, class: 'code' })),
      err, note,
      h('div', { class: 'row' }, h('button', { class: 'btn primary', type: 'submit', disabled: signIn.busy }, signIn.busy ? 'Checking' : 'Sign in')),
      h('div', { class: 'row' },
        h('button', { class: 'textbtn', type: 'button', disabled: signIn.busy, onclick: resendCode }, 'Send a new code'),
        h('button', { class: 'textbtn', type: 'button', onclick: () => { Object.assign(signIn, { step: 'email', err: '', note: '' }); render(); } }, 'Use a different email')),
      help);
    setTimeout(() => { const c = $('si-code'); if (c && !signIn.busy && document.activeElement !== c) c.focus(); });
  } else {
    card = h('form', { class: 'sheet signin-card', onsubmit: askForCode, novalidate: true },
      h('p', { class: 'step' }, 'Step 1 of 2 · Your email'),
      h('h2', null, 'Sign in'),
      h('p', null, 'For grown-ups. No password: we email you a code. This device stays signed in.'),
      h('div', { class: 'field' }, h('label', { for: 'si-email' }, 'Your email'),
        h('input', { type: 'email', id: 'si-email', autocomplete: 'email', maxlength: 254, value: signIn.email })),
      err,
      h('div', { class: 'row' }, h('button', { class: 'btn primary', type: 'submit', disabled: signIn.busy }, signIn.busy ? 'Sending' : 'Email me a code')),
      help);
  }
  return [h('div', { class: 'signin' }, signInHero(), signInPerks(), card)];
}
function signedInLine() {             // "Signed in as jay@example.com. Sign out" on the picker and the Parents page
  const me = LOCAL.me;
  return env.local && me && me.email
    ? h('p', { class: 'small muted' }, 'Signed in as ' + me.email + '. ', h('button', { class: 'textbtn', type: 'button', onclick: signOut }, 'Sign out'))
    : null;
}
