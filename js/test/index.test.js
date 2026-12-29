import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import * as x from '../src/index.js';

const shared = (f) => JSON.parse(fs.readFileSync(new URL(`../../shared/${f}`, import.meta.url), 'utf8'));

test('counts and extracts like twitter-text', () => {
  for (const v of shared('vectors.json')) {
    assert.equal(x.weightedLength(v.text), v.length, v.text);
    assert.deepEqual(x.extractUrls(v.text), v.urls, v.text);
    assert.deepEqual(x.extractMentions(v.text), v.mentions, v.text);
    assert.deepEqual(x.extractHashtags(v.text), v.hashtags, v.text);
  }
});

test('threads fit the limit and match the Python package', () => {
  for (const v of shared('threads.json')) {
    const posts = x.splitThread(v.text, v.options);
    assert.deepEqual(posts, v.posts);
    for (const p of posts) assert.ok(x.weightedLength(p) <= (v.options.limit ?? 280));
  }
  assert.deepEqual(x.splitThread('  '), []);
  assert.throws(() => x.splitThread('a', { numbering: 'roman' }));
});

test('dates', () => {
  assert.equal(x.snowflakeToDate('1212092628029698048').toISOString(), '2019-12-31T19:26:16.771Z');
  assert.equal(x.snowflakeToDate('20'), null);
  assert.equal(x.snowflakeToDate('abc'), null);
  assert.throws(() => x.snowflakeToDate(1212092628029698048), TypeError);
  const day = new Date('2026-01-01T00:00:00Z');
  assert.equal(+x.snowflakeToDate(x.dateToSnowflake(day)), +day);
  assert.throws(() => x.dateToSnowflake('2009-01-01'), RangeError);
});

test('links', () => {
  assert.deepEqual(x.parsePostUrl('https://twitter.com/jack/status/20?s=46'), { id: '20', username: 'jack', url: 'https://x.com/jack/status/20' });
  assert.deepEqual(x.parsePostUrl('x.com/i/web/status/123/photo/1'), { id: '123', username: null, url: 'https://x.com/i/status/123' });
  assert.equal(x.parsePostUrl('https://notx.com/a/status/1'), null);
  assert.equal(x.parseUsername('https://x.com/jack/with_replies'), 'jack');
  assert.equal(x.parseUsername('x.com/home'), null);
  assert.equal(x.intentUrl({ text: 'a & b', url: 'https://x.y/?a=1', via: '@me', hashtags: ['#one', 'two'] }),
    'https://x.com/intent/tweet?text=a%20%26%20b&url=https%3A%2F%2Fx.y%2F%3Fa%3D1&via=me&hashtags=one%2Ctwo');
});

test('engagement rate', () => {
  assert.equal(x.engagementRate({ likes: 8, replies: 2, impressions: 1000 }), 1);
  assert.equal(x.engagementRate({ likes: 8, impressions: 0 }), null);
});
