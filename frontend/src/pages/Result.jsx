import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { getSaved } from '../api';
import Proof from '../components/Proof';
import { useLastCheck, useSession } from '../store';

const LANGUAGES = { es: 'Spanish', fr: 'French', de: 'German', hi: 'Hindi' };
const PARTS = [
  ['fake_news_detection', 'Trustworthy wording'],
  ['bias_analysis', 'Balance'],
  ['emotional_manipulation', 'Calm tone'],
  ['linguistic_quality', 'Names its sources'],
  ['source_reliability', 'The site’s rating'],
];
const VERDICTS = {
  'Very Low': 'Heavy persuasion. Check this one before you trust it.',
  Low: 'A lot of this is written to persuade.',
  Moderate: 'Mostly plain, with some wording to watch.',
  High: 'Written plainly.',
};

function Scale({ score }) {
  return (
    <div aria-hidden="true" className="mt-6">
      <div className="relative h-3 bg-[linear-gradient(90deg,#CBD4E3_calc(40%-2px),transparent_0_40%,#CBD4E3_0_calc(60%-2px),transparent_0_60%,#CBD4E3_0_calc(80%-2px),transparent_0_80%,#CBD4E3_0)]">
        <div className="absolute inset-y-0 left-0 bg-marker" style={{ width: `${score}%` }} />
        <div className="absolute -inset-y-2 w-1 -translate-x-1/2 bg-pencil" style={{ left: `${score}%` }} />
      </div>
      <div className="mt-3 flex text-sm">
        <span className="w-[40%]">Very low</span><span className="w-[20%]">Low</span>
        <span className="w-[20%]">Moderate</span><span className="w-[20%]">High</span>
      </div>
    </div>
  );
}

function summaryOf(result) {
  const { explanation: e, source_info: source } = result;
  return [
    `TruthLens writing score: ${Math.round(result.credibility_score)} out of 100`,
    source.title && `Story: ${source.title}`,
    source.url,
    e.flags.length ? `Marked: ${e.flags.map((f) => `${f.label} (${f.count})`).join(', ')}` : 'Nothing was marked.',
    'This rates how the story is written, not whether it is true.',
  ].filter(Boolean).join('\n');
}

function Result({ result }) {
  const [copied, setCopied] = useState('');
  const { explanation, source_info: source, metadata, analysis } = result;
  const score = Math.round(result.credibility_score);

  async function copy() {
    try {
      await navigator.clipboard.writeText(summaryOf(result));
      setCopied('Copied');
    } catch {
      setCopied('Your browser blocked copying');
    }
  }

  return (
    <>
      <section className="grid gap-x-14 gap-y-8 lg:grid-cols-2">
        <div>
          <h1 className="text-4xl font-extrabold leading-tight tracking-tight sm:text-5xl">{VERDICTS[result.credibility_level]}</h1>
          <p className="mt-4 text-lg">
            Writing score <strong className="text-ink">{score} out of 100</strong>.{' '}
            {explanation.marked_sentences === 0
              ? 'No sentence was marked.'
              : `${explanation.marked_sentences} of ${explanation.sentence_count} sentences ${explanation.marked_sentences === 1 ? 'has' : 'have'} wording to check.`}{' '}
            This rates how the story is written, not whether it’s true.
          </p>
          <Scale score={result.credibility_score} />
          <div className="no-print mt-7 flex flex-wrap items-center gap-3">
            <Link to="/" className="button">Check another story</Link>
            <button className="button-plain" onClick={copy}>Copy summary</button>
            <button className="button-plain" onClick={() => window.print()}>Print</button>
            <span role="status" className="text-sm font-semibold text-ink">{copied}</span>
          </div>
        </div>

        <div className="space-y-8">
          <div>
            <h2 className="text-xl">Before you share it</h2>
            <ul className="mt-2 list-disc space-y-1.5 pl-5 marker:text-pencil">
              {result.recommendations.map((r) => <li key={r}>{r}</li>)}
            </ul>
          </div>
          <div>
            <h2 className="text-xl">How the score adds up</h2>
            <dl className="mt-2 grid grid-cols-[auto_minmax(3rem,1fr)_auto] items-center gap-x-4 gap-y-2">
              {PARTS.map(([key, name]) => {
                const value = analysis.breakdown[key].score;
                return (
                  <div key={key} className="contents">
                    <dt>{name}</dt>
                    <div aria-hidden="true" className="h-2 bg-rule">
                      {value !== null && <div className="h-full bg-pencil" style={{ width: `${value}%` }} />}
                    </div>
                    <dd className="text-right font-semibold tabular-nums text-ink">{value === null ? 'Not rated' : Math.round(value)}</dd>
                  </div>
                );
              })}
            </dl>
          </div>
        </div>
      </section>

      {source.url && (
        <p className="mt-10 max-w-[80ch]">
          From <a className="link break-all" href={source.url} rel="noreferrer nofollow" target="_blank">{source.domain}</a>
          {source.author && `, by ${source.author}`}
          {source.publish_date && `, ${new Date(source.publish_date).toLocaleDateString(undefined, { dateStyle: 'long' })}`}.{' '}
          {source.notes
            ? `${source.notes.replace(/\.$/, '')}. The project’s authors rate the site ${Math.round(source.reliability_score)} out of 100.`
            : 'This site isn’t in the project’s list, so it counted neither for nor against the story.'}
        </p>
      )}
      {metadata.translated && (
        <p className="mt-6">Translated from {LANGUAGES[metadata.language]} before checking. The marks are on the English version.</p>
      )}

      <div className="mt-10">
        <Proof explanation={explanation} title={source.title} />
      </div>
      <p className="mt-4 text-sm">
        {metadata.word_count.toLocaleString()} words, checked with {metadata.method === 'model' ? 'a trained language model and word lists' : 'word lists and fixed rules'}.
      </p>
    </>
  );
}

export function LastResult() {
  const result = useLastCheck((s) => s.result);
  if (result) return <Result result={result} />;
  return (
    <>
      <h1 className="text-4xl">No story checked yet</h1>
      <p className="mt-3">Results stay here until you close the tab. <Link className="link" to="/">Check a story</Link></p>
    </>
  );
}

export function SavedResult() {
  const { id } = useParams();
  const last = useLastCheck((s) => s.result);
  const token = useSession((s) => s.token);
  const [saved, setSaved] = useState({ id: null });
  const current = last?.article_id === id ? last : null;

  useEffect(() => {
    if (current) return undefined;
    let ignore = false;
    getSaved(id).then(
      (result) => !ignore && setSaved({ id, result }),
      (error) => !ignore && setSaved({ id, error: error.message }),
    );
    return () => { ignore = true; };
  }, [id, current, token]);

  if (current) return <Result result={current} />;
  if (saved.id !== id) return <p role="status">Opening…</p>;
  if (saved.result) return <Result result={saved.result} />;
  return (
    <>
      <h1 className="text-4xl">This result can’t be opened</h1>
      <p className="mt-3">
        {saved.error} <Link className="link" to={token ? '/history' : '/sign-in'}>{token ? 'Go to your history' : 'Sign in'}</Link>
      </p>
    </>
  );
}
