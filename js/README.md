# twigor-x-utils

X (Twitter) helpers for JavaScript: read the date in a post ID, count characters the way X does, split threads, parse links and build share links. No dependencies, no API key, no network calls. Works in Node 18+ and in browsers.

```sh
npm install twigor-x-utils
```

```js
import { snowflakeToDate, weightedLength, splitThread, parsePostUrl, intentUrl } from 'twigor-x-utils';

snowflakeToDate('1212092628029698048');        // 2019-12-31T19:26:16.771Z
weightedLength('Read this https://example.com/a-very-long-path'); // 33
splitThread(longText, { numbering: 'paren' }); // ['… (1/4)', '… (2/4)', …]
parsePostUrl('https://twitter.com/jack/status/20?s=46');
// { id: '20', username: 'jack', url: 'https://x.com/jack/status/20' }
intentUrl({ text: 'Worth a read', url: 'https://example.com' });
```

Pass post IDs as strings. They are too large for JavaScript numbers.

| Function | Returns |
|---|---|
| `snowflakeToDate(id)` | `Date` or `null` |
| `dateToSnowflake(date)` | smallest ID at that moment, as a string |
| `parsePostUrl(input)` | `{ id, username, url }` or `null` |
| `parseUsername(input)` | username or `null` |
| `intentUrl({ text, url, via, hashtags })` | link to the X composer |
| `weightedLength(text)` | length as X counts it |
| `remaining(text, limit?)`, `isValidLength(text, limit?)` | number, boolean |
| `splitThread(text, { limit, numbering, position })` | array of posts |
| `extractUrls`, `extractMentions`, `extractHashtags` | arrays of strings |
| `engagementRate({ likes, reposts, replies, quotes, bookmarks, impressions, followers })` | percentage or `null` |

## How it counts

Links count as 23, emoji and CJK characters as 2, and most other characters as 1, after NFC normalization. Results are tested against [twitter-text](https://github.com/twitter/twitter-text) 3.1.0. They can differ in a few cases:

- newer top-level domains that twitter-text does not know are treated as links
- a domain glued to other text without a space (`日本語-foo.com`) may be read differently
- usernames longer than 15 characters are not returned, and mentions or hashtags inside a link are ignored

The 280 limit is the default. Pass your own `limit` for longer Premium posts.

## Dates

Post IDs carry their creation time since November 4, 2010. Older IDs are sequential, so they return nothing rather than a wrong date.

## Official X documentation

- [X IDs](https://docs.x.com/fundamentals/x-ids): what a post ID contains, and why JavaScript needs it as a string
- [Counting characters](https://docs.x.com/fundamentals/counting-characters): the rules behind the 280 limit
- [Web intent](https://docs.x.com/x-for-websites/post-button/guides/web-intent): the share link format and its parameters
- [twitter-text](https://github.com/twitter/twitter-text): X's own text library, used to test this one

## No-code versions

Maintained by [Twigor](https://twigor.com/tools/), which has the same tools for the browser, including [Tweet ID to Date](https://twigor.com/tools/tweet-id-to-date/) and [Character Counter](https://twigor.com/tools/twitter-character-counter/). Not affiliated with X Corp.

MIT license.
