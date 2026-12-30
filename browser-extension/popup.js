const DEFAULT_SERVER = 'http://localhost:8000';
const LIMIT = 50000;
const $ = (id) => document.getElementById(id);
const server = async () => (await chrome.storage.sync.get({ server: DEFAULT_SERVER })).server;

// Runs inside the page: the text of the article, without menus and comments where the page marks them
function readPage() {
  const root = document.querySelector('article') || document.querySelector('main') || document.body;
  const paragraphs = [...root.querySelectorAll('h1, h2, p')].map((p) => p.innerText.trim()).filter((t) => t.length > 40);
  return paragraphs.join('\n') || root.innerText;
}

async function check(getText) {
  $('check').disabled = true;
  $('result').hidden = true;
  $('status').textContent = 'Checking…';
  try {
    const text = (await getText()).slice(0, LIMIT);
    const address = await server();
    let response;
    try {
      response = await fetch(`${address}/analyze/text`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text }),
      });
    } catch {
      throw new Error(`Can’t reach ${address}. Start the TruthLens server, or change its address below.`);
    }
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'The server couldn’t check this text.');
    show(data);
    $('status').textContent = '';
  } catch (error) {
    $('status').textContent = error.message;
  }
  $('check').disabled = false;
}

function show({ credibility_score, explanation }) {
  const labels = Object.fromEntries(explanation.flags.map((f) => [f.type, f.label]));
  $('score').textContent = Math.round(credibility_score);
  $('summary').textContent = explanation.marked_sentences
    ? `Sentences with wording to check: ${explanation.marked_sentences} of ${explanation.sentence_count}`
    : 'No sentence was marked.';
  $('sentences').replaceChildren(
    ...explanation.sentences.filter((s) => s.marks.length).map(({ text, marks }) => {
      const item = document.createElement('li');
      let at = 0;
      for (const mark of marks) {
        const word = document.createElement('mark');
        word.textContent = text.slice(mark.start, mark.end);
        item.append(text.slice(at, mark.start), word);
        at = mark.end;
      }
      const note = document.createElement('span');
      note.textContent = [...new Set(marks.map((m) => labels[m.type]))].join(', ');
      item.append(text.slice(at), note);
      return item;
    }),
  );
  $('result').hidden = false;
}

$('check').addEventListener('click', () =>
  check(async () => {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    try {
      const [{ result }] = await chrome.scripting.executeScript({ target: { tabId: tab.id }, func: readPage });
      return result;
    } catch {
      throw new Error('This page can’t be read. Select its text, right-click it, and choose “Check this text with TruthLens”.');
    }
  }),
);

$('settings').addEventListener('submit', async (event) => {
  event.preventDefault();
  const address = $('server').value.trim().replace(/\/+$/, '');
  const { hostname, origin, protocol } = new URL(address);
  const isLocal = ['localhost', '127.0.0.1'].includes(hostname);
  if (!isLocal && protocol !== 'https:') {
    $('status').textContent = 'Use an https address, so nobody can read the text on its way.';
    return;
  }
  // Chrome asks you before the extension may talk to a server on the internet
  if (!isLocal && !(await chrome.permissions.request({ origins: [`${origin}/*`] }))) return;
  await chrome.storage.sync.set({ server: address });
  $('server').value = address;
  $('status').textContent = 'Saved.';
});

server().then((address) => { $('server').value = address; });
if (location.search === '?selection') {
  $('check').hidden = true;
  check(async () => (await chrome.storage.session.get({ selection: '' })).selection);
}
