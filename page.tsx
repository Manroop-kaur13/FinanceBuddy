'use client';
import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { Activity, Eye, EyeOff, Lock, Mail, ShieldCheck, User, AlertCircle, Loader2 } from 'lucide-react';
import { ApiError, getToken, login, register, saveToken } from '../../lib/auth';

type Mode = 'login' | 'register';

export default function LoginPage() {
  const router = useRouter();
  const [mode, setMode] = useState<Mode>('login');
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [show, setShow] = useState(false);
  const [remember, setRemember] = useState(true);
  const [error, setError] = useState('');
  const [info, setInfo] = useState('');
  const [busy, setBusy] = useState(false);

  useEffect(() => { if (getToken()) router.replace('/'); }, [router]);

  const isRegister = mode === 'register';
  const switchMode = (m: Mode) => { setMode(m); setError(''); setInfo(''); };

  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError(''); setInfo('');
    const cleanEmail = email.trim();
    if (isRegister && !name.trim()) return setError('Enter your name.');
    if (!/^\S+@\S+\.\S+$/.test(cleanEmail)) return setError('Enter a valid email address.');
    if (isRegister && password.length < 8) return setError('Password must be at least 8 characters.');
    if (!password) return setError('Enter your password.');
    setBusy(true);
    try {
      if (isRegister) {
        await register(name.trim(), cleanEmail, password);
        setInfo('Account created. Signing you in…');
      }
      const { access_token } = await login(cleanEmail, password);
      saveToken(access_token, remember);
      router.replace('/');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Something went wrong. Please try again.');
      setBusy(false);
    }
  }

  return (
    <div className="auth-page">
      <section className="auth-aside" aria-hidden="true">
        <div className="brand"><div className="brand-mark"><Activity size={19} /></div><span>FinanceBuddy</span></div>
        <h2>Personal finance,<br />made clear.</h2>
        <p>Track accounts, budgets, bills, goals and investments in one calm workspace.</p>
        <div className="auth-secure"><ShieldCheck size={16} /> Passwords are hashed with Argon2 and sessions can be revoked.</div>
      </section>

      <main className="auth-main">
        <form className="auth-card" onSubmit={submit} noValidate>
          <div className="brand auth-brand-mobile"><div className="brand-mark"><Activity size={19} /></div><span>FinanceBuddy</span></div>
          <h1>{isRegister ? 'Create your account' : 'Welcome back'}</h1>
          <p className="auth-sub">{isRegister ? 'Start tracking your money in a minute.' : 'Sign in to continue to your workspace.'}</p>

          {error && <div className="auth-alert" role="alert"><AlertCircle size={16} />{error}</div>}
          {info && <div className="auth-alert auth-ok" role="status">{info}</div>}

          {isRegister && (
            <label className="auth-field"><span>Full name</span>
              <div className="auth-input"><User size={16} /><input value={name} onChange={e => setName(e.target.value)} autoComplete="name" placeholder="Your name" maxLength={120} /></div>
            </label>
          )}
          <label className="auth-field"><span>Email</span>
            <div className="auth-input"><Mail size={16} /><input type="email" value={email} onChange={e => setEmail(e.target.value)} autoComplete="email" placeholder="you@example.com" /></div>
          </label>
          <label className="auth-field"><span>Password</span>
            <div className="auth-input"><Lock size={16} />
              <input type={show ? 'text' : 'password'} value={password} onChange={e => setPassword(e.target.value)} autoComplete={isRegister ? 'new-password' : 'current-password'} placeholder={isRegister ? 'At least 8 characters' : 'Your password'} maxLength={128} />
              <button type="button" className="auth-eye" onClick={() => setShow(!show)} aria-label={show ? 'Hide password' : 'Show password'}>{show ? <EyeOff size={16} /> : <Eye size={16} />}</button>
            </div>
          </label>

          <label className="auth-remember"><input type="checkbox" checked={remember} onChange={e => setRemember(e.target.checked)} /> Keep me signed in on this device</label>

          <button className="auth-submit" type="submit" disabled={busy}>
            {busy ? <><Loader2 size={16} className="auth-spin" /> {isRegister ? 'Creating account…' : 'Signing in…'}</> : isRegister ? 'Create account' : 'Sign in'}
          </button>

          <p className="auth-switch">
            {isRegister ? 'Already have an account?' : 'New to FinanceBuddy?'}{' '}
            <button type="button" onClick={() => switchMode(isRegister ? 'login' : 'register')}>{isRegister ? 'Sign in' : 'Create an account'}</button>
          </p>
        </form>
      </main>
    </div>
  );
}
