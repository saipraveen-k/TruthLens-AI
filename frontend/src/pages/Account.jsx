import { useState } from 'react';
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom';
import { logIn, register } from '../api';
import { useSession } from '../store';

export default function Account({ isNew = false }) {
  const { state } = useLocation();
  const from = state?.from || '/';
  const navigate = useNavigate();
  const token = useSession((s) => s.token);
  const signIn = useSession((s) => s.signIn);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  if (token && !busy) return <Navigate to={from} replace />;

  async function submit(event) {
    event.preventDefault();
    const fields = Object.fromEntries(new FormData(event.currentTarget));
    setBusy(true);
    setError('');
    try {
      signIn(await (isNew ? register(fields) : logIn(fields)));
      navigate(from, { replace: true });
    } catch (problem) {
      setError(problem.message);
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto max-w-md">
      <h1 className="text-4xl font-extrabold tracking-tight">{isNew ? 'Create an account' : 'Sign in'}</h1>
      <p className="mt-2">It keeps the stories you check. You don’t need one to use TruthLens.</p>
      <form onSubmit={submit} className="mt-7 space-y-5">
        {isNew && (
          <label className="block font-semibold text-ink">
            Name
            <input name="name" required maxLength={100} autoComplete="name" className="field mt-1 font-normal" />
          </label>
        )}
        <label className="block font-semibold text-ink">
          Email
          <input name="email" type="email" required autoComplete="email" className="field mt-1 font-normal" />
        </label>
        <label className="block font-semibold text-ink">
          Password
          <input
            name="password" type="password" required minLength={isNew ? 8 : undefined} maxLength={72}
            autoComplete={isNew ? 'new-password' : 'current-password'} className="field mt-1 font-normal"
          />
          {isNew && <span className="mt-1 block text-sm font-normal text-body">At least 8 characters</span>}
        </label>
        {error && <p role="alert" className="font-semibold text-error">{error}</p>}
        <button className="button w-full" disabled={busy}>{isNew ? 'Create account' : 'Sign in'}</button>
      </form>
      <p className="mt-6">
        {isNew ? 'Already have an account? ' : 'New here? '}
        <Link className="link" to={isNew ? '/sign-in' : '/register'} state={state}>{isNew ? 'Sign in' : 'Create an account'}</Link>
      </p>
    </div>
  );
}
