import { test } from 'node:test';
import assert from 'node:assert/strict';
import { questionnaire } from '../src/lib/family-review.js';

test('a pergunta é texto e o formulário não transfere dados pela rede', () => {
  const html = questionnaire('Quem é? </h1><script>bad()</script>', 'demo');
  assert.ok(html.includes('&lt;script&gt;bad()&lt;/script&gt;'));
  assert.equal(html.match(/<script>/g).length, 1);
  assert.ok(html.includes("default-src 'none'"));
  assert.ok(html.includes('family-reply.json'));
  assert.ok(!html.includes('fetch('));
});
