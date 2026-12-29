// twigor-x-utils: small helpers for X (Twitter) IDs, links and post text. No dependencies, no network.
import { TLDS } from './tlds.js';

export const SNOWFLAKE_EPOCH_MS = 1288834974657;
export const FIRST_SNOWFLAKE_ID = 29700859247n; // smaller post IDs are sequential and carry no date
export const MAX_POST_LENGTH = 280;
export const URL_LENGTH = 23;

const MAX_ID = (1n << 63n) - 1n;

/* ---------- IDs ---------- */

function toId(id) {
  if (typeof id === 'number' && !Number.isSafeInteger(id)) {
    throw new TypeError('This ID is too large for a JavaScript number. Pass it as a string or BigInt.');
  }
  const s = String(id).trim();
  if (!/^\d{1,19}$/.test(s)) return null;
  const n = BigInt(s);
  return n <= MAX_ID ? n : null;
}

/** Creation time of a post, or null when the ID is invalid or predates snowflake IDs (Nov 4, 2010). */
export function snowflakeToDate(id) {
  const n = toId(id);
  if (n === null || n < FIRST_SNOWFLAKE_ID) return null;
  return new Date(Number(n >> 22n) + SNOWFLAKE_EPOCH_MS);
}

/** Smallest ID possible at a given moment. Useful as a since_id / max_id boundary. */
export function dateToSnowflake(date) {
  const ms = date instanceof Date ? date.getTime() : new Date(date).getTime();
  if (!Number.isFinite(ms)) throw new TypeError('Invalid date.');
  if (ms < SNOWFLAKE_EPOCH_MS) throw new RangeError('Snowflake IDs start on November 4, 2010.');
  return (BigInt(ms - SNOWFLAKE_EPOCH_MS) << 22n).toString();
}

/* ---------- Links ---------- */

const HOST_RE = /^(?:(?:www|mobile|m)\.)?(?:twitter|x)\.com$/i;
const RESERVED = new Set(['i', 'home', 'explore', 'search', 'settings', 'intent', 'share', 'hashtag', 'messages', 'notifications', 'compose', 'login', 'signup', 'tos', 'privacy', 'about', 'jobs']);

function xPath(input) {
  const s = String(input).trim();
  let u;
  try { u = new URL(/^https?:\/\//i.test(s) ? s : `https://${s}`); } catch { return null; }
  return HOST_RE.test(u.hostname) ? u.pathname.split('/').filter(Boolean) : null;
}

/** Read a post link (or a bare ID). Returns { id, username, url } or null. */
export function parsePostUrl(input) {
  const s = String(input).trim();
  if (/^\d{1,19}$/.test(s)) return { id: s, username: null, url: `https://x.com/i/status/${s}` };
  const parts = xPath(s);
  if (!parts) return null;
  const i = parts.findIndex((p) => p === 'status' || p === 'statuses');
  if (i < 1 || !/^\d{1,19}$/.test(parts[i + 1] ?? '')) return null;
  const id = parts[i + 1];
  const username = parts[0] !== 'i' && /^\w{1,15}$/.test(parts[0]) ? parts[0] : null;
  return { id, username, url: `https://x.com/${username ?? 'i'}/status/${id}` };
}

/** "@name", "name" or a profile/post link → "name", or null. */
export function parseUsername(input) {
  const s = String(input).trim().replace(/^@/, '');
  if (/^[A-Za-z0-9_]{1,15}$/.test(s)) return s;
  const first = xPath(s)?.[0] ?? '';
  return /^[A-Za-z0-9_]{1,15}$/.test(first) && !RESERVED.has(first.toLowerCase()) ? first : null;
}

/** Link that opens the X composer with the text filled in. The reader still has to press Post. */
export function intentUrl({ text = '', url, via, hashtags } = {}) {
  const q = [];
  const add = (k, v) => q.push(`${k}=${encodeURIComponent(v)}`);
  if (text) add('text', text);
  if (url) add('url', url);
  if (via) add('via', String(via).replace(/^@/, ''));
  const tags = (Array.isArray(hashtags) ? hashtags : String(hashtags ?? '').split(','))
    .map((t) => String(t).trim().replace(/^#/, '')).filter(Boolean);
  if (tags.length) add('hashtags', tags.join(','));
  return `https://x.com/intent/tweet${q.length ? `?${q.join('&')}` : ''}`;
}

/* ---------- Text ---------- */

const EMOJI = /[#*0-9]\uFE0F?\u20E3|\p{Regional_Indicator}{2}|(?![\u00A9\u00AE](?!\uFE0F))\p{Extended_Pictographic}(?:\uFE0F|[\u{1F3FB}-\u{1F3FF}])?(?:[\u{E0020}-\u{E007F}]+|(?:\u200D\p{Extended_Pictographic}(?:\uFE0F|[\u{1F3FB}-\u{1F3FF}])?)*)/gu;
const L = 'a-z0-9\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u024f';
const PATH = `(?:[${L}\\u0400-\\u04ff!*';:=+,.$/%#\\[\\]\\-\\u2013_~@|&]*(?:\\([^\\s()]*\\)[${L}\\u0400-\\u04ff!*';:=+,.$/%#\\[\\]\\-\\u2013_~@|&]*)*(?:[${L}\\u0400-\\u04ff=_#/+\\-]|\\([^\\s()]*\\)))`;
const URL_RE = new RegExp(
  `(?<![A-Za-z0-9@\\uFF20$#\\uFF03])(?:(https?://)(?:[${L}](?:[${L}_-]*[${L}])?\\.)+|(?:[a-z0-9](?:[a-z0-9_-]*[a-z0-9])?\\.)+)(?:${TLDS})(?![a-z0-9@+-])(?::[0-9]+)?(?:/${PATH}?)?(?:\\?[a-z0-9!?*'@();:&=+$/%#\\[\\]\\-_.,~|]*[a-z0-9\\-_&=#/])?`, 'giu');

function urlMatches(text) {
  const out = [];
  for (const m of text.matchAll(URL_RE)) {
    if (!m[1] && /[-_./]$/.test(text.slice(0, m.index))) continue;
    out.push({ url: m[0], start: m.index, end: m.index + m[0].length });
  }
  return out;
}

const light = (c) => c <= 0x10ff || (c >= 0x2000 && c <= 0x200d) || (c >= 0x2010 && c <= 0x201f) || (c >= 0x2032 && c <= 0x2037);

function plainLength(s) {
  let n = 0;
  const rest = s.replace(EMOJI, () => { n += 2; return ''; });
  for (const ch of rest) n += light(ch.codePointAt(0)) ? 1 : 2;
  return n;
}

/** Length the way X counts it: links are 23, emoji and CJK characters are 2, most other characters are 1. */
export function weightedLength(text) {
  const t = String(text).normalize('NFC');
  let n = 0, last = 0;
  for (const { start, end } of urlMatches(t)) {
    n += plainLength(t.slice(last, start)) + URL_LENGTH;
    last = end;
  }
  return n + plainLength(t.slice(last));
}

export function remaining(text, limit = MAX_POST_LENGTH) {
  return limit - weightedLength(text);
}

export function isValidLength(text, limit = MAX_POST_LENGTH) {
  return String(text).trim() !== '' && weightedLength(text) <= limit;
}

function hardSplit(word, max) {
  const units = word.match(new RegExp(`${EMOJI.source}|[\\s\\S]`, 'gu')) ?? [];
  const out = [];
  let cur = '';
  for (const u of units) {
    if (cur && weightedLength(cur + u) > max) { out.push(cur); cur = u; } else cur += u;
  }
  if (cur) out.push(cur);
  return out;
}

function pack(text, max) {
  const out = [];
  let cur = '';
  const fits = (s) => weightedLength(s) <= max;
  const flush = () => { if (cur) out.push(cur); cur = ''; };
  const join = (piece, glue) => {
    if (!fits(cur ? cur + glue + piece : piece)) return false;
    cur = cur ? cur + glue + piece : piece;
    return true;
  };
  for (const para of text.split(/\n\s*\n/).map((p) => p.trim()).filter(Boolean)) {
    if (join(para, '\n\n')) continue;
    flush();
    if (join(para, '')) continue;
    for (const line of para.split('\n').map((l) => l.trim()).filter(Boolean)) {
      let glue = '\n';
      for (const sentence of line.replace(/([.!?\u2026\u3002][)"'\u201d\u2019]*)\s+/gu, '$1\n').split('\n')) {
        if (join(sentence, glue)) { glue = ' '; continue; }
        flush();
        glue = ' ';
        if (join(sentence, '')) continue;
        for (const word of sentence.split(/\s+/)) {
          if (join(word, ' ')) continue;
          flush();
          if (join(word, '')) continue;
          const bits = hardSplit(word, max);
          cur = bits.pop();
          out.push(...bits);
        }
      }
    }
  }
  flush();
  return out;
}

const LABEL = { slash: (i, n) => `${i}/${n}`, paren: (i, n) => `(${i}/${n})`, open: (i) => `${i}/` };

/**
 * Split long text into posts. Breaks between paragraphs, then sentences, then words.
 * numbering: 'slash' (1/5), 'paren' ((1/5)), 'open' (1/) or 'none'. position: 'end' or 'start'.
 */
export function splitThread(text, { limit = MAX_POST_LENGTH, numbering = 'slash', position = 'end' } = {}) {
  if (numbering !== 'none' && !LABEL[numbering]) throw new TypeError(`Unknown numbering: ${numbering}`);
  if (!(limit >= 30)) throw new RangeError('limit must be 30 or more.');
  const t = String(text).replace(/\r\n?/g, '\n').normalize('NFC').trim();
  if (!t) return [];
  if (weightedLength(t) <= limit) return [t];
  if (numbering === 'none') return pack(t, limit);
  const label = LABEL[numbering];
  for (let digits = 1; ; digits++) {
    const biggest = 10 ** digits - 1;
    const parts = pack(t, limit - label(biggest, biggest).length - 1);
    if (parts.length <= biggest) {
      return parts.map((p, i) => (position === 'start' ? `${label(i + 1, parts.length)} ${p}` : `${p} ${label(i + 1, parts.length)}`));
    }
  }
}

export function extractUrls(text) {
  return urlMatches(String(text)).map((m) => m.url);
}

function withoutUrls(text) {
  let out = '', last = 0;
  for (const { start, end } of urlMatches(text)) { out += text.slice(last, start) + ' '; last = end; }
  return out + text.slice(last);
}

/** Usernames without the @, in order, repeats kept. */
export function extractMentions(text) {
  return [...withoutUrls(String(text)).matchAll(/(?<![A-Za-z0-9_!#$%&*@\uFF20])[@\uFF20]([A-Za-z0-9_]{1,15})(?![A-Za-z0-9_@\uFF20\u00c0-\u024f]|:\/\/)/g)].map((m) => m[1]);
}

/** Hashtags without the #, in order, repeats kept. A tag needs at least one letter. */
export function extractHashtags(text) {
  return [...withoutUrls(String(text)).matchAll(/(?<![\p{L}\p{M}\p{Nd}_&])[#\uFF03](?!\uFE0F|\u20E3)([\p{L}\p{M}\p{Nd}_]*[\p{L}\p{M}][\p{L}\p{M}\p{Nd}_]*)(?![\p{L}\p{M}\p{Nd}_#\uFF03]|:\/\/)/gu)].map((m) => m[1]);
}

/* ---------- Metrics ---------- */

/** Engagements as a percentage of impressions (or followers). Returns null when there is nothing to divide by. */
export function engagementRate({ likes = 0, reposts = 0, replies = 0, quotes = 0, bookmarks = 0, impressions, followers } = {}) {
  const base = impressions ?? followers;
  return base > 0 ? ((likes + reposts + replies + quotes + bookmarks) / base) * 100 : null;
}
