import { useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { checkLink, checkPdf, checkText } from '../api';
import { REPORT, RUMOUR } from '../samples';
import { useLastCheck, useSession } from '../store';

const WAYS = { text: 'Text', link: 'Link', pdf: 'PDF' };
const MAX_MB = 10;

export default function CheckForm() {
  const [way, setWay] = useState('text');
  const [text, setText] = useState('');
  const [link, setLink] = useState('');
  const [file, setFile] = useState(null);
  const [over, setOver] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const picker = useRef(null);
  const user = useSession((s) => s.user);
  const show = useLastCheck((s) => s.show);
  const navigate = useNavigate();

  function choose(picked) {
    if (!picked) return;
    if (!/\.pdf$/i.test(picked.name)) return setError('That isn’t a PDF. Choose a file that ends in .pdf.');
    if (picked.size > MAX_MB * 1024 * 1024) return setError(`That file is too large. The limit is ${MAX_MB} MB.`);
    setError('');
    setFile(picked);
  }

  async function submit(event) {
    event.preventDefault();
    if (way === 'text' && !text.trim()) return setError('Paste some text first.');
    if (way === 'link' && !link.trim()) return setError('Paste a link first.');
    if (way === 'pdf' && !file) return setError('Choose a PDF first.');
    setBusy(true);
    setError('');
    try {
      const result = await (way === 'text' ? checkText(text) : way === 'link' ? checkLink(link) : checkPdf(file));
      show(result);
      navigate(result.article_id ? `/saved/${result.article_id}` : '/result');
    } catch (problem) {
      setError(problem.message);
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} noValidate>
      <fieldset className="flex gap-1">
        <legend className="sr-only">What do you want to check?</legend>
        {Object.entries(WAYS).map(([id, name]) => (
          <label
            key={id}
            className={`flex min-h-11 cursor-pointer items-center rounded-t-md px-5 font-semibold has-[:focus-visible]:outline has-[:focus-visible]:outline-[3px] has-[:focus-visible]:outline-pencil ${way === id ? 'bg-white text-ink' : 'text-body hover:text-pencil'}`}
          >
            <input
              type="radio" name="way" value={id} checked={way === id} className="sr-only"
              onChange={() => { setWay(id); setError(''); }}
            />
            {name}
          </label>
        ))}
      </fieldset>

      <div className="rounded-b-md rounded-tr-md bg-white p-4 sm:p-5">
        <div className="min-h-[13rem]">
          {way === 'text' && (
            <>
              <label htmlFor="text" className="sr-only">Article text</label>
              <textarea
                id="text" rows={7} maxLength={50000} value={text} onChange={(e) => setText(e.target.value)}
                placeholder="Paste the article here" className="field resize-y font-article text-[1.1rem] leading-relaxed"
              />
              <p className="mt-2 text-sm">
                No story to hand? Try{' '}
                <button type="button" className="link" onClick={() => setText(RUMOUR)}>a miracle cure</button> or{' '}
                <button type="button" className="link" onClick={() => setText(REPORT)}>a council report</button>.
              </p>
            </>
          )}
          {way === 'link' && (
            <>
              <label htmlFor="link" className="font-semibold text-ink">Article address</label>
              <input
                id="link" type="url" inputMode="url" value={link} onChange={(e) => setLink(e.target.value)}
                placeholder="https://example.com/news/story" className="field mt-1"
              />
              <p className="mt-2 text-sm">Some sites block automatic reading. If yours does, paste the text instead.</p>
            </>
          )}
          {way === 'pdf' && (
            <div
              onDragOver={(e) => { e.preventDefault(); setOver(true); }}
              onDragLeave={() => setOver(false)}
              onDrop={(e) => { e.preventDefault(); setOver(false); choose(e.dataTransfer.files[0]); }}
              className={`flex min-h-[13rem] flex-col items-center justify-center gap-3 rounded-md border-2 border-dashed p-5 text-center ${over ? 'border-pencil bg-desk' : 'border-rule'}`}
            >
              <p className="break-all font-semibold text-ink">{file ? file.name : 'Drop a PDF here'}</p>
              <button type="button" className="button-plain" onClick={() => picker.current.click()}>
                {file ? 'Choose another file' : 'Choose a file'}
              </button>
              <input ref={picker} type="file" accept="application/pdf,.pdf" aria-label="PDF file" className="sr-only" tabIndex={-1} onChange={(e) => choose(e.target.files[0])} />
              <p className="text-sm">Up to {MAX_MB} MB. Scanned pages can’t be read.</p>
            </div>
          )}
        </div>

        {error && <p role="alert" className="mt-3 font-semibold text-error">{error}</p>}
        <div className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-2">
          <button className="button" disabled={busy}>{busy ? 'Checking…' : 'Check this story'}</button>
          <p className="text-sm">{user ? 'The result is saved to your history.' : 'It isn’t added to a history unless you sign in.'}</p>
        </div>
      </div>
    </form>
  );
}
