import { useEffect, useState } from 'react';
import { getSources } from '../api';

const TEAM = [
  ['K. Sai Praveen', 'Language model, explanations and data'],
  ['S. Lakshmikanth Sai', 'Bias detection and emotion analysis'],
  ['P. Reshma', 'Front end and design'],
];
const WEIGHTS = [
  ['Trustworthy wording', 40, 'Clickbait, sensational words and vague sources lower it. Named sources raise it.'],
  ['Balance', 20, 'Loaded words, one-sided political phrases and opinion lower it.'],
  ['Calm tone', 20, 'Fear, anger and pressure to act lower it.'],
  ['The site’s rating', 15, 'Only for sites in the list below. Otherwise the other parts share its weight.'],
  ['Names its sources', 5, 'Attributing claims raises it. Rumour words lower it.'],
];

export default function About() {
  const [sources, setSources] = useState([]);
  const [error, setError] = useState('');
  useEffect(() => {
    let ignore = false;
    getSources().then((list) => !ignore && setSources(list), (problem) => !ignore && setError(problem.message));
    return () => { ignore = true; };
  }, []);

  return (
    <div className="max-w-[72ch] space-y-14 text-lg">
      <section>
        <h1 className="text-4xl font-extrabold tracking-tight sm:text-5xl">How TruthLens works</h1>
        <p className="mt-4">
          It reads a story sentence by sentence and looks for wording that tries to persuade. By default it uses word lists
          and fixed rules, so the same text always gets the same score, and every mark can be explained. Whoever runs the
          server can add trained language models.
        </p>
        <p className="mt-4">
          The score hasn’t been tested against a set of real and fake articles, so treat it as a reading aid. It can’t
          tell you whether a story is true.
        </p>
      </section>

      <section>
        <h2 className="text-2xl">What goes into the score</h2>
        <dl className="mt-4 divide-y divide-rule border-y border-rule text-base">
          {WEIGHTS.map(([name, weight, note]) => (
            <div key={name} className="grid grid-cols-[4rem_minmax(0,1fr)] gap-x-4 py-3">
              <dd className="row-span-2 text-2xl font-extrabold tabular-nums text-pencil">{weight}%</dd>
              <dt className="font-bold text-ink">{name}</dt>
              <dd>{note}</dd>
            </div>
          ))}
        </dl>
      </section>

      <section>
        <h2 className="text-2xl">Rated sites</h2>
        <p className="mt-3">These ratings are the project authors’ own estimates. They don’t come from a study or an outside body.</p>
        {error && <p role="alert" className="mt-3 text-base font-semibold text-error">{error}</p>}
        {sources.length > 0 && (
          <table className="mt-4 w-full border-y border-rule text-left text-base">
            <thead>
              <tr className="text-ink"><th scope="col" className="py-2 pr-4">Site</th><th scope="col" className="hidden py-2 pr-4 sm:table-cell">About</th><th scope="col" className="py-2 text-right">Rating</th></tr>
            </thead>
            <tbody className="divide-y divide-rule border-t border-rule">
              {sources.map((s) => (
                <tr key={s.source_id}>
                  <th scope="row" className="py-2 pr-4 font-semibold text-ink">{s.domain_name}</th>
                  <td className="hidden py-2 pr-4 sm:table-cell">{s.notes}</td>
                  <td className="py-2 text-right font-semibold tabular-nums text-ink">{s.reliability_score === null ? 'Not rated' : Math.round(s.reliability_score)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>

      <section>
        <h2 className="text-2xl">What happens to your text</h2>
        <p className="mt-3">
          The server keeps each result for an hour in case the same text is checked again, and clears it the next time
          someone checks a story after that. If you’re signed in, the story and its result are also saved to your history
          until you delete them. If the server’s owner has set up translation, text in other languages is sent to Google
          to be translated.
        </p>
      </section>

      <section>
        <h2 className="text-2xl">Who made it</h2>
        <ul className="mt-3 space-y-2">
          {TEAM.map(([name, work]) => <li key={name}><strong className="text-ink">{name}</strong><br /><span className="text-base">{work}</span></li>)}
        </ul>
      </section>
    </div>
  );
}
