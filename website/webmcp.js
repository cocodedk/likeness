// WebMCP: gives an AI agent in the visitor's browser a few typed tools for this page.
// Every answer is read from the page at call time, so the text lives only in the HTML.
// Makes no request. Silent when the browser has no document.modelContext.
// Loaded as a module (deferred, and its names stay out of the page's global scope).
const text = (el) => (el ? el.textContent.replace(/\s+/g, ' ').trim() : '');
const all = (sel) => Array.from(document.querySelectorAll(sel));
const NONE = { type: 'object', properties: {}, additionalProperties: false };
const STR = { type: 'string' };
const STRS = { type: 'array', items: STR };
const shape = (props) => ({
  type: 'object',
  properties: { ok: { type: 'boolean' }, ...props },
  required: ['ok', ...Object.keys(props)],
  additionalProperties: false,
});
const PAGE_HOME = 'home';
const PAGE_PRIVACY = 'privacy';
const kind = () => (document.querySelector('.prose') ? PAGE_PRIVACY : PAGE_HOME);
const readOnly = { readOnlyHint: true };

const describe = {
  name: 'describe',
  title: 'Describe this page',
  description:
    'Says what this page is: its kind (home or privacy), language, title, summary, headings and the tools it offers; call it first.',
  inputSchema: NONE,
  outputSchema: shape({ page: STR, language: STR, title: STR, summary: STR, headings: STRS, tools: STRS }),
  annotations: readOnly,
  execute: async () => ({
    ok: true,
    page: kind(),
    language: document.documentElement.lang,
    title: document.title,
    summary: document.querySelector('meta[name="description"]')?.content || '',
    headings: all('main h1, main h2').map(text),
    tools: toolsFor(kind()).map((t) => t.name),
  }),
};

const getDownload = {
  name: 'get_download',
  title: 'Where to get the app',
  description:
    'Gives the APK download link, the source code link, the license and the Android version the app needs.',
  inputSchema: NONE,
  outputSchema: shape({ apk: STR, source: STR, license: STR, requires: STR }),
  annotations: readOnly,
  execute: async () => ({
    ok: true,
    apk: document.querySelector('a[data-link="apk"]')?.href || '',
    source: document.querySelector('a[data-link="source"]')?.href || '',
    license: text(document.querySelector('[data-license]')),
    requires: text(document.querySelector('[data-requires]')),
  }),
};

const listSteps = {
  name: 'list_steps',
  title: 'How a scan works',
  description: 'Lists the steps of a face scan in order, as {title, text}.',
  inputSchema: NONE,
  outputSchema: shape({
    steps: {
      type: 'array',
      items: {
        type: 'object',
        properties: { title: STR, text: STR },
        required: ['title', 'text'],
        additionalProperties: false,
      },
    },
  }),
  annotations: readOnly,
  execute: async () => ({
    ok: true,
    steps: all('#how .steps li').map((li) => ({
      title: text(li.querySelector('h3')),
      text: text(li.querySelector('p')),
    })),
  }),
};

const listTips = {
  name: 'list_tips',
  title: 'Tips for a good scan',
  description: 'Lists the tips for taking a good scan, one sentence each.',
  inputSchema: NONE,
  outputSchema: shape({ tips: STRS }),
  annotations: readOnly,
  execute: async () => ({ ok: true, tips: all('#tips .plain li').map(text) }),
};

const getPrivacySummary = {
  name: 'get_privacy_summary',
  title: 'Privacy policy in short',
  description: 'Gives the privacy policy as its points, the date it was last updated and the contact address.',
  inputSchema: NONE,
  outputSchema: shape({ updated: STR, points: STRS, contact: STR }),
  annotations: readOnly,
  execute: async () => ({
    ok: true,
    updated: text(document.querySelector('.prose .meta')),
    points: all('.prose ul li').map(text),
    contact: (document.querySelector('.prose a[href^="mailto:"]')?.href || '').replace('mailto:', ''),
  }),
};

const toolsFor = (page) =>
  page === PAGE_PRIVACY ? [describe, getPrivacySummary] : [describe, getDownload, listSteps, listTips];

const registry = document.modelContext;
if (registry && typeof registry.registerTool === 'function') {
  // One refused tool must not stop the others, and nothing here may reject.
  for (const tool of toolsFor(kind())) {
    Promise.resolve()
      .then(() => registry.registerTool(tool))
      .catch(() => {});
  }
}
