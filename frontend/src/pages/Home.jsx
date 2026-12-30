import CheckForm from '../components/CheckForm';
import { CHECKS } from '../samples';

function MarkedSample() {
  const turn = (n) => ({ '--turn': n });
  return (
    <figure className="being-marked sheet grid gap-x-7 gap-y-6 px-6 py-8 sm:grid-cols-[minmax(0,1fr)_11rem] sm:px-8 sm:py-10 lg:rotate-[0.6deg]">
      <p className="font-article text-[1.6rem] leading-[1.6] text-ink">
        <mark style={turn(0)}>Scientists have found</mark> a <mark style={turn(1)}>miracle</mark> cure that{' '}
        <mark style={turn(2)}>they don’t want</mark> you to know about. Doctors are furious.{' '}
        <mark style={turn(3)}>Share this</mark> before it’s taken down.
      </p>
      <ul className="space-y-3 border-l-[3px] border-pencil pl-4 text-sm leading-snug text-pencil">
        <li className="note" style={turn(0)}><strong>Unnamed source</strong><br />Which scientists?</li>
        <li className="note" style={turn(1)}><strong>Clickbait</strong><br />Says it’s amazing, not what it is.</li>
        <li className="note" style={turn(2)}><strong>Hidden-truth claim</strong><br />Who are “they”?</li>
        <li className="note" style={turn(3)}><strong>Pressure</strong><br />Why the hurry?</li>
      </ul>
      <figcaption className="text-sm sm:col-span-2">A made-up example, marked by hand.</figcaption>
    </figure>
  );
}

export default function Home() {
  return (
    <>
      <div className="grid gap-x-14 gap-y-10 lg:grid-cols-[minmax(0,1.05fr)_minmax(0,1fr)]">
        <section>
          <h1 className="text-[2.6rem] font-extrabold leading-[1.02] tracking-[-0.025em] sm:text-6xl">
            See how a story is trying to persuade you
          </h1>
          <p className="mb-7 mt-5 max-w-[52ch] text-lg">
            Paste a news story. TruthLens marks the loaded words, the unnamed sources and the pressure to share,
            and explains each one in the margin.
          </p>
          <CheckForm />
        </section>
        <aside aria-label="Example" className="lg:pt-6">
          <MarkedSample />
        </aside>
      </div>

      <section className="mt-24">
        <h2 className="text-3xl tracking-tight">What gets marked</h2>
        <dl className="mt-6 divide-y divide-rule border-y border-rule">
          {CHECKS.map((c) => (
            <div key={c.label} className="grid gap-x-8 gap-y-1 py-4 md:grid-cols-[11rem_minmax(0,1fr)_minmax(0,1fr)] md:items-baseline">
              <dt className="font-bold text-pencil">{c.label}</dt>
              <dd className="font-article text-[1.15rem] text-ink">{c.before}<mark>{c.marked}</mark>{c.after}</dd>
              <dd>{c.why}</dd>
            </div>
          ))}
        </dl>
      </section>

      <section className="mt-16 max-w-[62ch]">
        <h2 className="text-3xl tracking-tight">What it can’t do</h2>
        <p className="mt-3 text-lg">
          TruthLens doesn’t know what happened. A calm, well-written story can be false, and an angry one can be true.
          Use the marks to decide what to look up, then look it up.
        </p>
      </section>
    </>
  );
}
