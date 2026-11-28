function render() {
  document.querySelector('.book').classList.toggle('gate', !!(env.signingIn || env.picking));
  document.querySelector('.book').classList.toggle('signin', !!env.signingIn);   // the sign-in page draws its own bigger header
  if (env.signingIn) { $('view').replaceChildren(...viewSignIn()); return; }      // another device signs in first (12d-sign-in.js)
  if (env.picking) { $('view').replaceChildren(...viewPicker()); return; }       // who's practicing? (12c-child-picker.js)
  const route = ['practice', 'progress', 'parents', 'mock', 'score'].find(r => location.hash === '#' + r) || 'home';
  for (const r of ['home', 'practice', 'mock', 'score', 'progress', 'parents']) { const a = $('tab-' + r); if (r === route) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current'); }
  $('view').replaceChildren(...(route === 'progress' ? viewProgress() : route === 'parents' ? viewParents() : route === 'mock' ? viewMock() : route === 'score' ? viewScore() : route === 'home' ? viewHome() : viewPractice()));
  document.querySelector('.book').classList.toggle('wide', !!$('view').querySelector('.work'));     // room for the scratchpad beside the problem
  if (route === 'practice' && cur && cur.p) { if (cur.chatOpen) renderChat(); if (cur.target.mode !== 'placement' && placedNote && cur.checked) placedNote = false; }
}
window.addEventListener('hashchange', render);

async function boot() {
  S = newState();
  render();
  const use = n => (window.claude && window.claude.use) ? window.claude.use(n).catch(() => null) : Promise.resolve(null);
  const [sample, db, user] = await Promise.all([use('sample'), use('db'), use('user')]);
  env.sample = sample;
  if (!sample && await findLocalServer()) { env.sample = localSample(); env.local = true; }
  if (db && user) { try { const id = await user.id(); if (id) { env.db = db; env.base = 'data/users/' + id; } } catch (e) {} }
  let saved = null;
  if (env.local) {
    let kids = null;
    [kids, LOCAL.me] = await Promise.all([api('GET', '/api/children').catch(e => e), api('GET', '/api/auth/me').catch(() => null)]);
    if (kids && kids.code === 'sign_in') { env.ready = true; env.signingIn = true; render(); return; }   // boot again once signed in
    if (!Array.isArray(kids)) kids = null;
    if (kids) {
      LOCAL.kids = kids;
      LOCAL.child = LOCAL.picked = chosenChild(kids);
      if (LOCAL.child == null) { env.ready = true; env.picking = true; render(); return; }   // boot again once a child is picked
      try { saved = await loadLocalState(); } catch (e) { saved = null; }
    }
    if (!saved) { LOCAL.child = null; showNotice("Couldn't load progress from the home computer, so for now it is kept in this browser."); }
  }
  if (!saved) saved = await loadState();
  if (saved && saved.v === 1) S = Object.assign(newState(), saved);
  if (!Array.isArray(S.custom)) S.custom = [];
  if (S.contest === 'olympiad') S.contest = 'moems';          // the CREST entry was replaced by MOEMS
  for (const t of S.custom) if (Array.isArray(t.contests)) t.contests = [...new Set(t.contests.map(c => c === 'olympiad' ? 'moems' : c))].filter(c => MAP.contests[c]);
  if (S.contest && S.contest !== 'both' && !MAP.contests[S.contest]) S.contest = null;
  syncCustom();
  if (!Array.isArray(S.mocks)) S.mocks = [];
  if (!S.days || typeof S.days !== 'object' || Array.isArray(S.days)) S.days = {};
  if (!S.goals || typeof S.goals !== 'object') S.goals = { day: 10, week: 50 };
  if (typeof S.points !== 'number' || !(S.points >= 0)) S.points = 0;
  if (!S.topicPts || typeof S.topicPts !== 'object' || Array.isArray(S.topicPts)) S.topicPts = {};
  if (typeof S.name !== 'string') S.name = '';
  mock = env.local && LOCAL.child ? await localLoadMock(LOCAL.summary).catch(() => null) : await loadMock();
  if (env.local && LOCAL.resume && S.contest) resumeProblem(LOCAL.resume);
  env.ready = true;
  if (mock && mock.phase === 'run' && Date.now() >= mock.endsAt) finishMock();   // time ran out while the page was closed
  else render();
}
boot();
