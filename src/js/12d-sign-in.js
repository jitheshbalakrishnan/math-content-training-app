/* ---------- on the home computer, from another device: sign in with a code sent by email ----------
   No passwords. The server emails a six-digit code to an address on its list (server/app/sign_in.py)
   and keeps the browser signed in with a cookie. The Mac itself never needs this. */
const signIn = { step: 'email', email: '', busy: false, err: '' };
async function askForCode(ev) {
  ev.preventDefault();
  const email = $('si-email').value.trim();
  if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) { signIn.err = 'Write the whole email address, like name@example.com.'; render(); return; }
  Object.assign(signIn, { busy: true, err: '', email });
  render();
  try { await api('POST', '/api/auth/start', { email }); signIn.step = 'code'; }
  catch (e) { signIn.err = e.code === 'offline' ? "Can't reach the home computer. Check that it is on." : e.detail || 'That did not work. Try again.'; }
  signIn.busy = false; render();
}
async function sendCode(ev) {
  ev.preventDefault();
  const code = $('si-code').value.replace(/\s/g, '');
  if (!/^\d{6}$/.test(code)) { signIn.err = 'The code is 6 numbers.'; render(); return; }
  Object.assign(signIn, { busy: true, err: '' });
  render();
  try { await api('POST', '/api/auth/verify', { email: signIn.email, code }); location.replace(location.pathname + '#home'); location.reload(); return; }
  catch (e) { signIn.err = e.code === 'offline' ? "Can't reach the home computer. Check that it is on." : e.detail || 'That did not work. Try again.'; }
  signIn.busy = false; render();
}
async function signOut() {
  await flushLocal();
  await api('POST', '/api/auth/sign-out').catch(() => {});
  try { for (const k of Object.keys(localStorage)) if (k.startsWith('mct-')) localStorage.removeItem(k); } catch (e) {}   // this device keeps nothing of the family's
  location.replace(location.pathname);
}
function viewSignIn() {
  const err = signIn.err ? h('p', { class: 'err', role: 'alert' }, signIn.err) : null;
  if (signIn.step === 'code') {
    const form = h('form', { class: 'sheet', onsubmit: sendCode },
      h('h2', null, 'Check your email'),
      h('p', null, 'We sent a 6-number code to ', h('strong', null, signIn.email), '. It works for 10 minutes.'),
      h('div', { class: 'field' }, h('label', { for: 'si-code' }, 'Code'),
        h('input', { type: 'text', id: 'si-code', inputmode: 'numeric', autocomplete: 'one-time-code', maxlength: 7, class: 'code' })),
      err,
      h('div', { class: 'row' }, h('button', { class: 'btn primary', type: 'submit', disabled: signIn.busy }, signIn.busy ? 'Checking' : 'Sign in'),
        h('button', { class: 'btn quiet', type: 'button', onclick: () => { Object.assign(signIn, { step: 'email', err: '' }); render(); } }, 'Use a different email')),
      h('p', { class: 'muted small' }, "No email? Look in spam, or ask the person who set up PuzzlePeak to add your address."));
    setTimeout(() => { const c = $('si-code'); if (c && document.activeElement !== c) c.focus(); });
    return [form];
  }
  return [h('form', { class: 'sheet', onsubmit: askForCode, novalidate: true },
    h('h2', null, 'Sign in'),
    h('p', null, 'For grown-ups. Sign in once on this device and it stays signed in. There is no password: we email you a code.'),
    h('div', { class: 'field' }, h('label', { for: 'si-email' }, 'Your email'),
      h('input', { type: 'email', id: 'si-email', autocomplete: 'email', maxlength: 254, value: signIn.email })),
    err,
    h('div', { class: 'row' }, h('button', { class: 'btn primary', type: 'submit', disabled: signIn.busy }, signIn.busy ? 'Sending' : 'Email me a code')))];
}
function signedInLine() {             // "Signed in as jay@example.com. Sign out" on the picker and the Parents page
  const me = LOCAL.me;
  return env.local && me && me.email
    ? h('p', { class: 'small muted' }, 'Signed in as ' + me.email + '. ', h('button', { class: 'textbtn', type: 'button', onclick: signOut }, 'Sign out'))
    : null;
}
