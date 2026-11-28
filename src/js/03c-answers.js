/* ---------- answers: multiple choice (Kangaroo) or a typed number (MOEMS, IMC) ----------
   A choice problem keeps the right choice's position in p.answer and his pick is a position.
   A typed problem has kind 'typed', p.answer is the key as text, p.accepted lists every form
   that counts, and his answer is the text he typed. typedMatches is the same rule as
   typed_matches in server/app/rules/answers.py; keep the two in step. */
function answerKind(contest) {        // 'typed' for a contest answered by writing the number
  const c = MAP.contests[contest === undefined ? S.contest : contest];
  return c && c.answer === 'typed' ? 'typed' : 'choice';
}
function contestGrade(contest) {      // the grade paper to write for, for a contest with a paper per grade
  const c = MAP.contests[contest === undefined ? S.contest : contest];
  if (!c || !Array.isArray(c.grades)) return null;
  return c.grades.includes(S.grade) ? S.grade : c.grades[0];
}
const isTyped = p => !!p && p.kind === 'typed';
const blankAnswer = a => a == null || (typeof a === 'string' && !a.trim());
function isRight(p, given) {
  if (blankAnswer(given)) return false;
  if (!isTyped(p)) return given === p.answer;
  const keys = (p.accepted || [p.answer]).filter(a => typeof a === 'string' && a.trim());   // a key the server has not shown yet marks nothing right
  return keys.length > 0 && typedMatches(String(given), keys);
}
function answerText(p, given) {       // how one answer reads on screen and to the tutor
  if (blankAnswer(given)) return 'no answer';
  return isTyped(p) ? '"' + String(given).trim() + '"' : LETTERS[given] + ') ' + (p.choice_figures ? figText(p.choice_figures[given]) : p.choices[given]);
}
const keyText = p => isTyped(p) ? p.answer : LETTERS[p.answer] + ') ' + p.choices[p.answer];

// Exact fractions as [numerator, denominator] BigInts, so 1/3 and 0.333 never pass for each other.
function ratio(text) {                // "2.5" or "-3" -> [n, d], or null
  const m = /^(-?)(\d*)\.?(\d*)$/.exec(text);
  if (!m || !(m[2] + m[3])) return null;
  return [BigInt((m[1] || '') + (m[2] + m[3] || '0')), 10n ** BigInt(m[3].length)];
}
function divide(a, b) {
  if (!a || !b || b[0] === 0n) return null;
  let n = a[0] * b[1], d = a[1] * b[0];
  if (d < 0n) { n = -n; d = -d; }
  return [n, d];
}
const sameRatio = (a, b) => a[0] * b[1] === b[0] * a[1];
function numberOf(text) {
  const t = String(text).replace(/,/g, '').trim().replace(/\s*\/\s*/g, '/');
  let m = /^(-?\d+)\s+(\d+)\/(\d+)$/.exec(t);              // a mixed number such as 2 1/2 (space required)
  if (m && BigInt(m[3])) {
    const whole = BigInt(m[1]), part = [BigInt(m[2]), BigInt(m[3])];
    return [whole * part[1] + (whole >= 0n ? part[0] : -part[0]), part[1]];
  }
  m = /^(-?\d*\.?\d+)(?:\/(-?\d*\.?\d+))?%?$/.exec(t);
  if (!m) return null;
  const v = divide(ratio(m[1]), m[2] ? ratio(m[2]) : [1n, 1n]);
  return v && t.endsWith('%') ? [v[0], v[1] * 100n] : v;
}
const plainText = t => String(t).trim().toLowerCase().replace(/,/g, '').replace(/\s+/g, ' ');
function leadingNumber(text) {        // the number in an answer followed by words only: "12 cm" -> 12
  const m = /^\s*\$?(-?\d[\d,]*(?:\.\d+)?(?:\s+\d+\/\d+|\/\d+)?)\s*[a-zA-Z²³°$%. ]*$/.exec(text);
  return m ? numberOf(m[1]) : null;
}
function typedMatches(given, accepted) {
  if (!given || !given.trim()) return false;
  const g = numberOf(given) || leadingNumber(given);
  return accepted.some(a => {
    if (plainText(given) === plainText(a)) return true;
    const v = numberOf(a) || leadingNumber(a);
    return !!(g && v && sameRatio(g, v));
  });
}
