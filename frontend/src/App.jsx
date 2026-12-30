import { useEffect } from 'react';
import { Link, NavLink, Route, Routes, useLocation, useNavigate } from 'react-router-dom';
import About from './pages/About';
import Account from './pages/Account';
import History from './pages/History';
import Home from './pages/Home';
import { LastResult, SavedResult } from './pages/Result';
import { useSession } from './store';

function Header() {
  const user = useSession((s) => s.user);
  const signOut = useSession((s) => s.signOut);
  const navigate = useNavigate();
  const item = ({ isActive }) =>
    `inline-flex min-h-11 items-center underline-offset-8 decoration-[3px] hover:text-pencil ${isActive ? 'text-ink underline decoration-marker' : ''}`;

  return (
    <header className="no-print mx-auto flex w-full max-w-6xl flex-wrap items-center justify-between gap-x-8 px-5 py-4 sm:px-8">
      <Link to="/" className="text-2xl font-extrabold tracking-tight text-ink">
        Truth<mark className="!mx-0">Lens</mark>
      </Link>
      <nav aria-label="Main" className="flex flex-wrap items-center gap-x-6 font-semibold">
        <NavLink to="/" end className={item}>Check</NavLink>
        <NavLink to="/history" className={item}>History</NavLink>
        <NavLink to="/about" className={item}>About</NavLink>
        {user ? (
          <button className="min-h-11 hover:text-pencil" onClick={() => { signOut(); navigate('/'); }}>Sign out</button>
        ) : (
          <NavLink to="/sign-in" className={item}>Sign in</NavLink>
        )}
      </nav>
    </header>
  );
}

const TITLES = { '/result': 'Result', '/history': 'History', '/about': 'About', '/sign-in': 'Sign in', '/register': 'Create an account' };

export default function App() {
  const { pathname } = useLocation();
  useEffect(() => {
    window.scrollTo(0, 0);
    const name = pathname.startsWith('/saved/') ? 'Result' : TITLES[pathname];
    document.title = name ? `${name} | TruthLens` : 'TruthLens: see how a story is trying to persuade you';
  }, [pathname]);

  return (
    <div className="flex min-h-screen flex-col">
      <Header />
      <main className="mx-auto w-full max-w-6xl flex-1 px-5 pb-20 pt-6 sm:px-8 sm:pt-10">
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/result" element={<LastResult />} />
          <Route path="/saved/:id" element={<SavedResult />} />
          <Route path="/history" element={<History />} />
          <Route path="/about" element={<About />} />
          <Route path="/sign-in" element={<Account key="in" />} />
          <Route path="/register" element={<Account key="new" isNew />} />
          <Route
            path="*"
            element={
              <>
                <h1 className="text-4xl">There’s no page here</h1>
                <p className="mt-3"><Link className="link" to="/">Check a story</Link></p>
              </>
            }
          />
        </Routes>
      </main>
      <footer className="no-print mx-auto w-full max-w-6xl px-5 sm:px-8">
        <p className="border-t border-rule py-6 text-sm">
          TruthLens rates how a story is written. It can’t tell you whether it’s true.{' '}
          <a className="link" href="https://github.com/saipraveen-k/TruthLens-AI">Source code</a>
        </p>
      </footer>
    </div>
  );
}
