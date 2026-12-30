import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { deleteSaved, getHistory } from '../api';
import { useSession } from '../store';

export default function History() {
  const token = useSession((s) => s.token);
  const [items, setItems] = useState(null);
  const [total, setTotal] = useState(0);
  const [asking, setAsking] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!token) return undefined;
    let ignore = false;
    getHistory().then(
      (page) => { if (!ignore) { setItems(page.articles); setTotal(page.total); } },
      (problem) => !ignore && setError(problem.message),
    );
    return () => { ignore = true; };
  }, [token]);

  const more = () =>
    getHistory(items.length).then((page) => setItems([...items, ...page.articles]), (problem) => setError(problem.message));

  const remove = (id) =>
    deleteSaved(id).then(
      () => { setItems(items.filter((i) => i.article_id !== id)); setTotal(total - 1); setAsking(null); setError(''); },
      (problem) => setError(problem.message),
    );

  return (
    <>
      <h1 className="text-4xl font-extrabold tracking-tight sm:text-5xl">Your history</h1>
      {error && <p role="alert" className="mt-4 font-semibold text-error">{error}</p>}
      {!token ? (
        <p className="mt-4 max-w-[60ch] text-lg">
          Sign in to keep the stories you check and open them again.{' '}
          <Link className="link" to="/sign-in" state={{ from: '/history' }}>Sign in</Link> or{' '}
          <Link className="link" to="/register" state={{ from: '/history' }}>create an account</Link>.
        </p>
      ) : !items ? (
        !error && <p role="status" className="mt-4">Loading…</p>
      ) : items.length === 0 ? (
        <p className="mt-4 text-lg">Nothing here yet. <Link className="link" to="/">Check your first story</Link></p>
      ) : (
        <>
          <ul className="mt-8 divide-y divide-rule border-y border-rule">
            {items.map((item) => (
              <li key={item.article_id} className="grid grid-cols-[3.5rem_minmax(0,1fr)] items-center gap-x-4 gap-y-2 py-4 sm:grid-cols-[4rem_minmax(0,1fr)_auto]">
                <span className="text-3xl font-extrabold tabular-nums text-ink">
                  <span className="sr-only">Writing score </span>{Math.round(item.credibility_score)}
                </span>
                <div>
                  <Link to={`/saved/${item.article_id}`} className="line-clamp-2 break-words font-article text-xl leading-snug text-ink underline-offset-4 hover:text-pencil hover:underline">
                    {item.title}
                  </Link>
                  <p className="text-sm">
                    {new Date(item.created_at).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' })}, {item.word_count.toLocaleString()} words
                  </p>
                </div>
                <div className="col-start-2 flex gap-2 sm:col-start-3">
                  {asking === item.article_id ? (
                    <>
                      <button className="button-plain !border-error !text-error" onClick={() => remove(item.article_id)}>Delete for good</button>
                      <button className="button-plain" onClick={() => setAsking(null)}>Keep</button>
                    </>
                  ) : (
                    <button className="button-plain" onClick={() => setAsking(item.article_id)}>
                      Delete<span className="sr-only"> {item.title}</span>
                    </button>
                  )}
                </div>
              </li>
            ))}
          </ul>
          {items.length < total && <button className="button-plain mt-6" onClick={more}>Show more</button>}
        </>
      )}
    </>
  );
}
