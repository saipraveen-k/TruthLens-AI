function groupByParagraph(sentences) {
  const paragraphs = new Map();
  for (const sentence of sentences) {
    if (!paragraphs.has(sentence.paragraph)) paragraphs.set(sentence.paragraph, []);
    paragraphs.get(sentence.paragraph).push(sentence);
  }
  return [...paragraphs.entries()];
}

function Sentence({ text, marks, labels }) {
  const parts = [];
  let at = 0;
  for (const mark of marks) {
    parts.push(text.slice(at, mark.start));
    parts.push(<mark key={mark.start} title={labels[mark.type]}>{text.slice(mark.start, mark.end)}</mark>);
    at = mark.end;
  }
  return <>{parts}{text.slice(at)} </>;
}

/** The article with its marked words, and a note beside each paragraph that has any. */
export default function Proof({ explanation, title }) {
  const labels = Object.fromEntries(explanation.flags.map((flag) => [flag.type, flag.label]));
  const reasons = Object.fromEntries(explanation.flags.map((flag) => [flag.type, flag.explanation]));
  const explained = new Set();

  const rows = groupByParagraph(explanation.sentences).map(([number, sentences]) => {
    const words = new Map();
    for (const { text, marks } of sentences) {
      for (const { type, start, end } of marks) {
        const word = text.slice(start, end);
        if (!words.has(type)) words.set(type, new Set());
        // Lower case, so "Shocking" and "SHOCKING" are listed once
        words.get(type).add(word.toLowerCase());
      }
    }
    // The reason is written out the first time only
    const notes = [...words].map(([type, found]) => {
      const reason = explained.has(type) ? null : reasons[type];
      explained.add(type);
      return { type, reason, words: [...found] };
    });
    return { number, sentences, notes };
  });

  return (
    <article className="sheet px-5 py-7 sm:px-9 sm:py-10">
      {title && <h2 className="mb-6 max-w-[34ch] text-2xl leading-tight">{title}</h2>}
      <div className="space-y-6">
        {rows.map(({ number, sentences, notes }) => (
          <div key={number} className="grid gap-x-10 gap-y-3 md:grid-cols-[minmax(0,1fr)_19rem]">
            <p className="break-words font-article text-[1.35rem] leading-[1.6] text-ink">
              {sentences.map((s, i) => <Sentence key={i} text={s.text} marks={s.marks} labels={labels} />)}
            </p>
            {notes.length > 0 && (
              <ul className="space-y-3 border-l-[3px] border-pencil pl-4 text-sm leading-snug text-pencil">
                {notes.map((note) => (
                  <li key={note.type}>
                    <strong>{labels[note.type]}:</strong>{' '}
                    <span className="break-words">{note.words.map((w) => `“${w}”`).join(', ')}</span>
                    {note.reason && <span className="mt-0.5 block text-body">{note.reason}</span>}
                  </li>
                ))}
              </ul>
            )}
          </div>
        ))}
      </div>
    </article>
  );
}
