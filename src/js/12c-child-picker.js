/* ---------- on the home computer: who's practicing? ----------
   Each browser remembers its last choice. Picking another child reloads the page, so nothing from
   one child's practice can carry over to another's. */
const LS_CHILD = 'mct-child';
let addingChild = false;
function chosenChild(kids) {          // the child asked for in the address, this browser's last choice, or the only child there is
  const q = new URLSearchParams(location.search), asked = Number(q.get('child'));
  if (q.has('child')) { q.delete('child'); history.replaceState(null, '', location.pathname + (q.toString() ? '?' + q : '') + location.hash); }
  let kept = null;
  try { kept = Number(localStorage.getItem(LS_CHILD)); } catch (e) {}
  for (const id of [asked, kept]) if (id && kids.some(k => k.id === id)) return id;
  return kids.length === 1 ? kids[0].id : null;
}
async function flushLocal() {         // let settings and answers still on their way reach the home computer first
  if (LOCAL.timer) { clearTimeout(LOCAL.timer); sendChildSave(); }
  const waits = [LOCAL.chain, cur && (cur.queue || cur.saved)].map(p => Promise.resolve(p).catch(() => {}));
  await Promise.race([Promise.all(waits), new Promise(r => setTimeout(r, 5000))]);
}
async function pickChild(id) {
  try { localStorage.setItem(LS_CHILD, String(id)); } catch (e) {}
  if (id === LOCAL.child) { env.picking = false; render(); return; }
  env.picking = 'going'; render();
  await flushLocal();
  location.replace(location.pathname + '?child=' + id + '#home');
}
const canSwitch = () => env.local && Array.isArray(LOCAL.kids) && !(mock && mock.phase === 'run');   // never in the middle of a test
function switchChild() { if (canSwitch()) { env.picking = true; addingChild = false; render(); } }
async function addChild(ev) {
  ev.preventDefault();
  const name = $('kid-name').value.trim().slice(0, 40), grade = Number($('kid-grade').value) || null, err = $('kid-error'), btn = $('kid-add');
  const fail = t => { err.textContent = t; err.hidden = false; btn.disabled = false; };
  if (!name) return fail('Write a first name.');
  btn.disabled = true;
  try { const k = await api('POST', '/api/children', { first_name: name, grade }); pickChild(k.id); }
  catch (e) { fail(e.status === 409 ? 'There is already a child called ' + name + '.' : e.code === 'offline' ? "Can't reach the home computer. Check that it is on." : 'That did not work. Try again.'); }
}
function viewPicker() {
  if (env.picking === 'going') return [h('div', { class: 'sheet' }, busyLine('Getting ready'))];
  const kids = LOCAL.kids || [];
  const back = LOCAL.child ? h('button', { class: 'btn quiet', type: 'button', onclick: () => { env.picking = false; render(); } }, 'Back') : null;
  const list = h('div', { class: 'sheet' },
    h('h2', null, kids.length ? "Who's practicing?" : 'Who will practice?'),
    kids.length
      ? h('div', { class: 'kids' }, kids.map(k => h('button', { class: 'btn kid', type: 'button', 'aria-current': k.id === LOCAL.child ? 'true' : null, onclick: () => pickChild(k.id) },
          k.first_name, k.grade ? h('span', { class: 'small muted' }, 'Grade ' + k.grade) : null)))
      : h('p', null, 'Add the first child to get started. Progress is saved on the home computer.'),
    back || kids.length ? h('div', { class: 'row' }, back,
      kids.length && !addingChild ? h('button', { class: 'btn quiet', type: 'button', onclick: () => { addingChild = true; render(); } }, 'Add a child') : null) : null,
    signedInLine());
  if (kids.length && !addingChild) return [list];
  const form = h('form', { class: 'sheet', onsubmit: addChild },
    h('h3', null, 'Add a child'),
    h('p', { class: 'muted small' }, 'For grown-ups. Each child gets their own levels, points and tests.'),
    h('div', { class: 'field' }, h('label', { for: 'kid-name' }, 'First name'),
      h('input', { type: 'text', id: 'kid-name', maxlength: 40, autocomplete: 'off' })),
    h('div', { class: 'field' }, h('label', { for: 'kid-grade' }, 'Grade'),
      h('select', { id: 'kid-grade' }, h('option', { value: '' }, 'Not set'), [3, 4, 5, 6, 7, 8].map(g => h('option', { value: g }, 'Grade ' + g)))),
    h('p', { class: 'err', id: 'kid-error', role: 'alert', hidden: true }),
    h('div', { class: 'row' }, h('button', { class: 'btn primary', type: 'submit', id: 'kid-add' }, 'Add and start')));
  return [list, form];
}
function switchLink() {               // "Not Sam? Switch" on Home and the Parents page
  return canSwitch() ? h('button', { class: 'textbtn', type: 'button', onclick: switchChild }, childName() ? 'Not ' + childName() + '? Switch' : 'Switch child') : null;
}
