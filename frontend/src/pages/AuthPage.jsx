import React, { useState, useEffect, useCallback, useRef } from 'react';
import {
  ShieldCheck,
  Terminal,
  Lock,
  Mail,
  User,
  Building2,
  Sparkles,
  Eye,
  EyeOff,
  ArrowRight,
  Cpu,
  CheckCircle2,
  AlertCircle,
  KeyRound,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export function AuthPage() {
  const { login, register, loginWithGoogle, loginAsGuest, loading } = useAuth();
  const [mode, setMode] = useState('login');

  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [org, setOrg] = useState('');
  const [role, setRole] = useState('AI Architect');
  const [password, setPassword] = useState('');
  const [remember, setRemember] = useState(true);
  const [showPassword, setShowPassword] = useState(false);

  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [googleError, setGoogleError] = useState('');

  const [isLoaded, setIsLoaded] = useState(false);
  useEffect(() => {
    const timer = setTimeout(() => setIsLoaded(true), 100);
    return () => clearTimeout(timer);
  }, []);

  const handleGoogleSignIn = useCallback(async (response) => {
    try {
      await loginWithGoogle(response.credential);
      setSuccess('Access verified via Google. Initializing neural console...');
    } catch (err) {
      setError(err?.message || 'Google sign-in failed. Please try again.');
    }
  }, [loginWithGoogle]);

  const googleInitRef = useRef(false);

  useEffect(() => {
    if (googleInitRef.current) return;

    const clientId = import.meta.env.VITE_GOOGLE_CLIENT_ID;
    if (!clientId || clientId === 'YOUR_GOOGLE_CLIENT_ID') {
      setGoogleError('Google sign-in is not configured on this deployment. Use email or Guest Mode.');
      return;
    }

    const loadGoogleScript = () => {
      if (typeof window.google === 'undefined') {
        return false;
      }

      try {
        window.google.accounts.id.initialize({
          client_id: clientId,
          callback: handleGoogleSignIn,
          auto_select: false,
          cancel_on_tap_outside: true,
        });

        const googleBtnContainer = document.getElementById('google-signin-button');
        if (googleBtnContainer) {
          googleBtnContainer.innerHTML = '';
          window.google.accounts.id.renderButton(
            googleBtnContainer,
            {
              type: 'standard',
              theme: 'filled_black',
              size: 'large',
              text: 'continue_with',
              shape: 'rectangular',
              width: 300,
            }
          );
        }
        googleInitRef.current = true;
        return true;
      } catch (err) {
        console.warn('Google Identity Services initialization failed:', err);
        setGoogleError('Google sign-in failed to initialize. Check that this origin is authorized for the Client ID.');
        return true;
      }
    };

    // Poll until google script is loaded (give up after ~10s)
    let attempts = 0;
    const interval = setInterval(() => {
      attempts += 1;
      if (typeof window.google !== 'undefined') {
        clearInterval(interval);
        loadGoogleScript();
      } else if (attempts > 100) {
        clearInterval(interval);
        if (!googleInitRef.current) {
          setGoogleError('Could not load Google Identity Services. Check your network / ad-blocker, or use email.');
        }
      }
    }, 100);

    // Also try immediately in case it's already loaded
    if (typeof window.google !== 'undefined') {
      clearInterval(interval);
      loadGoogleScript();
    }

    return () => clearInterval(interval);
  }, [handleGoogleSignIn]);

  const getPasswordStrength = (pass) => {
    if (!pass) return 0;
    let score = 0;
    if (pass.length >= 8) score += 25;
    if (/[A-Z]/.test(pass)) score += 25;
    if (/[0-9]/.test(pass)) score += 25;
    if (/[^A-Za-z0-9]/.test(pass)) score += 25;
    return score;
  };

  const strength = getPasswordStrength(password);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSuccess('');

    const cleanEmail = email.trim().toLowerCase();
    if (!cleanEmail || !password) {
      setError('Please provide your operator email and password credentials.');
      return;
    }

    if (mode === 'register' && password.length < 6) {
      setError('Security key must contain at least 6 characters.');
      return;
    }

    try {
      if (mode === 'login') {
        await login(cleanEmail, password);
        setSuccess('Access verified. Initializing neural console...');
      } else {
        await register({ name, email: cleanEmail, password, org, role });
        setSuccess('Operator workspace provisioned successfully.');
      }
    } catch (err) {
      const msg = err?.message || 'Authentication handshaking failed.';
      if (/already registered|already taken/i.test(msg)) {
        setError(`${msg}. That account already exists — switch to Sign In instead.`);
      } else if (/invalid email or password/i.test(msg)) {
        setError('Invalid email or password. If you just registered, use the same credentials on the Sign In tab.');
      } else {
        setError(msg);
      }
    }
  };

  const handleForgotKey = () => {
    setError('');
    setSuccess('Password reset is not available in this build. Use Guest Mode to continue, or ask the server admin to reset your password in the database.');
  };

  return (
    <div className="relative min-h-screen w-full bg-[#050505] text-[#F5F5F5] flex flex-col overflow-hidden font-sans selection:bg-violet-500 selection:text-white">
      {/* Background */}
      <div className="fixed inset-0 pointer-events-none z-0">
        <div className="absolute top-[-20%] left-[50%] translate-x-[-50%] w-[1000px] h-[600px] bg-gradient-to-b from-violet-900/10 via-transparent to-transparent blur-[120px] rounded-full" />
        <div
          className="absolute inset-0 opacity-[0.02]"
          style={{
            backgroundImage: `linear-gradient(rgba(255,255,255,0.5) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.5) 1px, transparent 1px)`,
            backgroundSize: '60px 60px',
          }}
        />
      </div>

      {/* Header */}
      <header className={`relative z-10 w-full flex items-center justify-between px-6 sm:px-10 py-5 border-b border-white/[0.06] transition-all duration-700 ${isLoaded ? 'opacity-100 translate-y-0' : 'opacity-0 -translate-y-4'}`}>
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-violet-500 to-indigo-600 flex items-center justify-center shadow-[0_0_20px_rgba(139,92,246,0.3)]">
            <Sparkles className="w-4.5 h-4.5 text-white" />
          </div>
          <div className="flex items-baseline gap-2">
            <span className="font-display text-2xl font-bold text-white tracking-tight">AEVRIX</span>
            <span className="font-mono text-[9px] uppercase tracking-[0.15em] text-black bg-white/90 px-2 py-0.5 font-bold rounded">
              CORE
            </span>
          </div>
        </div>

        <div className="hidden sm:flex items-center gap-3 font-mono text-[10px] text-zinc-400 bg-white/[0.03] px-4 py-2 rounded-full border border-white/[0.06]">
          <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse shadow-[0_0_6px_rgba(52,211,153,0.6)]" />
          <span className="text-zinc-200">NEURAL ENGINE 2.4 ONLINE</span>
          <span className="text-zinc-600">|</span>
          <span className="text-zinc-500">LATENCY 8ms</span>
        </div>
      </header>

      {/* Main Content - Full Width */}
      <main className="relative z-10 flex-1 flex items-center justify-center px-6 sm:px-10 py-8">
        <div className={`w-full max-w-xl transition-all duration-700 delay-200 ${isLoaded ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-8'}`}>

          {/* Badge */}
          <div className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-violet-500/10 border border-violet-500/20 mb-4 transition-all duration-500 delay-300 ${isLoaded ? 'opacity-100 translate-y-0' : 'opacity-0 -translate-y-2'}`}>
            <Cpu className="w-3 h-3 text-violet-400" />
            <span className="font-mono text-[10px] tracking-wider uppercase text-violet-300 font-medium">
              {mode === 'login' ? 'Authentication Gate' : 'Workspace Initialization'}
            </span>
          </div>

          {/* Headline */}
          <div className={`mb-6 transition-all duration-500 delay-400 ${isLoaded ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-2'}`}>
            <h1 className="text-3xl sm:text-4xl font-bold tracking-tight text-white mb-2">
              {mode === 'login' ? (
                <>Access <span className="font-serif italic font-normal text-violet-400">Autonomous Core</span></>
              ) : (
                <>Deploy <span className="font-serif italic font-normal text-violet-400">Operator Node</span></>
              )}
            </h1>
            <p className="text-sm text-zinc-400 leading-relaxed">
              {mode === 'login'
                ? 'Authenticate to synchronize memory graphs and dispatch agent tasks.'
                : 'Configure your identity to orchestrate autonomous multi-tool workflows.'}
            </p>
          </div>

          {/* Card */}
          <div className="bg-[#0a0a0a]/90 border border-white/[0.08] rounded-2xl p-6 sm:p-8 backdrop-blur-xl shadow-[0_20px_50px_-12px_rgba(0,0,0,0.8)]">

            {/* Tabs */}
            <div className="relative grid grid-cols-2 p-1 bg-black/60 rounded-xl border border-white/[0.06] mb-6">
              <div
                className="absolute top-1 bottom-1 w-[calc(50%-4px)] bg-white/[0.06] border border-white/[0.08] rounded-lg transition-all duration-300 ease-out"
                style={{ left: mode === 'login' ? '4px' : 'calc(50%)' }}
              />
              <button
                type="button"
                onClick={() => { setMode('login'); setError(''); setSuccess(''); }}
                className={`relative z-10 py-2 text-sm font-medium rounded-lg transition-colors duration-200 flex items-center justify-center gap-2 ${mode === 'login' ? 'text-white' : 'text-zinc-500 hover:text-zinc-300'}`}
              >
                <Lock className="w-4 h-4" />
                Sign In
              </button>
              <button
                type="button"
                onClick={() => { setMode('register'); setError(''); setSuccess(''); }}
                className={`relative z-10 py-2 text-sm font-medium rounded-lg transition-colors duration-200 flex items-center justify-center gap-2 ${mode === 'register' ? 'text-white' : 'text-zinc-500 hover:text-zinc-300'}`}
              >
                <User className="w-4 h-4" />
                Register
              </button>
            </div>

            {/* Alerts */}
            {error && (
              <div className="mb-4 p-3 rounded-xl bg-red-500/10 border border-red-500/20 text-red-300 text-sm flex items-center gap-2.5 animate-fade-in">
                <AlertCircle className="w-4 h-4 flex-shrink-0 text-red-400" />
                {error}
              </div>
            )}
            {success && (
              <div className="mb-4 p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/20 text-emerald-300 text-sm flex items-center gap-2.5 animate-fade-in">
                <CheckCircle2 className="w-4 h-4 flex-shrink-0 text-emerald-400" />
                {success}
              </div>
            )}

            {/* Form */}
            <form onSubmit={handleSubmit} className="space-y-4">
              {mode === 'register' && (
                <div className="space-y-1.5 animate-fade-in">
                  <label className="block text-[11px] font-mono uppercase tracking-wider text-zinc-400 font-medium">
                    Operator Identity
                  </label>
                  <div className="relative group">
                    <User className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-zinc-500 pointer-events-none group-focus-within:text-violet-400 transition-colors" />
                    <input
                      type="text"
                      required
                      placeholder="e.g. Prince Patel / Lead Architect"
                      value={name}
                      onChange={(e) => setName(e.target.value)}
                      className="w-full pl-10 pr-4 py-3 bg-black/40 border border-white/[0.08] rounded-xl text-sm text-white placeholder:text-zinc-600 focus:outline-none focus:border-violet-500/50 focus:ring-1 focus:ring-violet-500/20 focus:bg-black/60 transition-all duration-300"
                    />
                  </div>
                </div>
              )}

              <div className="space-y-1.5">
                <label className="block text-[11px] font-mono uppercase tracking-wider text-zinc-400 font-medium">
                  Work Email / Operator ID
                </label>
                <div className="relative group">
                  <Mail className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-zinc-500 pointer-events-none group-focus-within:text-violet-400 transition-colors" />
                  <input
                    type="email"
                    required
                    placeholder="operator@aevrix.ai"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    className="w-full pl-10 pr-4 py-3 bg-black/40 border border-white/[0.08] rounded-xl text-sm text-white placeholder:text-zinc-600 focus:outline-none focus:border-violet-500/50 focus:ring-1 focus:ring-violet-500/20 focus:bg-black/60 transition-all duration-300"
                  />
                </div>
              </div>

              {mode === 'register' && (
                <div className="grid grid-cols-2 gap-3 animate-fade-in">
                  <div className="space-y-1.5">
                    <label className="block text-[11px] font-mono uppercase tracking-wider text-zinc-400 font-medium">
                      Workspace
                    </label>
                    <div className="relative group">
                      <Building2 className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-zinc-500 pointer-events-none group-focus-within:text-violet-400 transition-colors" />
                      <input
                        type="text"
                        placeholder="Lab / Team"
                        value={org}
                        onChange={(e) => setOrg(e.target.value)}
                        className="w-full pl-9 pr-3 py-3 bg-black/40 border border-white/[0.08] rounded-xl text-sm text-white placeholder:text-zinc-600 focus:outline-none focus:border-violet-500/50 focus:ring-1 focus:ring-violet-500/20 transition-all duration-300"
                      />
                    </div>
                  </div>
                  <div className="space-y-1.5">
                    <label className="block text-[11px] font-mono uppercase tracking-wider text-zinc-400 font-medium">
                      Operator Role
                    </label>
                    <select
                      value={role}
                      onChange={(e) => setRole(e.target.value)}
                      className="w-full px-3 py-3 bg-black/40 border border-white/[0.08] rounded-xl text-sm text-white focus:outline-none focus:border-violet-500/50 focus:ring-1 focus:ring-violet-500/20 transition-all duration-300"
                    >
                      <option value="AI Architect">AI Architect</option>
                      <option value="MLOps Engineer">MLOps Engineer</option>
                      <option value="Executive Operator">Executive Operator</option>
                      <option value="Security Officer">Security Officer</option>
                    </select>
                  </div>
                </div>
              )}

              <div className="space-y-1.5">
                <div className="flex items-center justify-between">
                  <label className="text-[11px] font-mono uppercase tracking-wider text-zinc-400 font-medium">
                    Security Key / Passphrase
                  </label>
                  {mode === 'login' && (
                    <button
                      type="button"
                      onClick={handleForgotKey}
                      className="text-[11px] text-zinc-500 hover:text-violet-400 transition-colors"
                    >
                      Forgot key?
                    </button>
                  )}
                </div>
                <div className="relative group">
                  <KeyRound className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-zinc-500 pointer-events-none group-focus-within:text-violet-400 transition-colors" />
                  <input
                    type={showPassword ? 'text' : 'password'}
                    required
                    placeholder="••••••••••••"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="w-full pl-10 pr-11 py-3 bg-black/40 border border-white/[0.08] rounded-xl text-sm text-white placeholder:text-zinc-600 focus:outline-none focus:border-violet-500/50 focus:ring-1 focus:ring-violet-500/20 focus:bg-black/60 transition-all duration-300 font-mono tracking-widest"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 p-1 text-zinc-500 hover:text-violet-400 transition-colors"
                  >
                    {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                  </button>
                </div>

                {mode === 'register' && password && (
                  <div className="pt-1 space-y-1.5 animate-fade-in">
                    <div className="h-1 w-full bg-white/[0.04] rounded-full overflow-hidden flex">
                      <div
                        className={`h-full transition-all duration-500 ease-out ${
                          strength <= 25 ? 'bg-red-500 w-1/4' :
                          strength <= 50 ? 'bg-amber-500 w-2/4' :
                          strength <= 75 ? 'bg-violet-400 w-3/4' :
                          'bg-emerald-400 w-full'
                        }`}
                      />
                    </div>
                    <div className="flex justify-between text-[10px] font-mono text-zinc-500">
                      <span>STRENGTH</span>
                      <span className={
                        strength <= 25 ? 'text-red-400' :
                        strength <= 50 ? 'text-amber-400' :
                        strength <= 75 ? 'text-violet-400' :
                        'text-emerald-400'
                      }>
                        {strength <= 25 ? 'WEAK' : strength <= 50 ? 'FAIR' : strength <= 75 ? 'GOOD' : 'QUANTUM SECURE'}
                      </span>
                    </div>
                  </div>
                )}
              </div>

              {mode === 'login' && (
                <div className="flex items-center gap-2.5 pt-1">
                  <input
                    type="checkbox"
                    id="remember-me"
                    checked={remember}
                    onChange={(e) => setRemember(e.target.checked)}
                    className="w-4 h-4 rounded bg-black/40 border-white/20 text-violet-500 focus:ring-0 focus:ring-offset-0 cursor-pointer accent-violet-500"
                  />
                  <label htmlFor="remember-me" className="text-xs text-zinc-400 cursor-pointer select-none hover:text-zinc-300 transition-colors">
                    Persist session credentials on this machine
                  </label>
                </div>
              )}

              <div className="pt-2">
                <button
                  type="submit"
                  disabled={loading}
                  className="relative group w-full overflow-hidden rounded-xl py-3.5 px-4 bg-gradient-to-r from-violet-600 via-violet-500 to-indigo-600 text-white font-semibold text-sm uppercase tracking-wider transition-all duration-300 hover:shadow-[0_0_40px_rgba(139,92,246,0.4)] active:scale-[0.99] disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2.5"
                >
                  <div className="absolute inset-0 w-full h-full bg-gradient-to-r from-transparent via-white/20 to-transparent -translate-x-full group-hover:translate-x-full transition-transform duration-700 pointer-events-none" />
                  {loading ? (
                    <>
                      <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                      <span>Synchronizing...</span>
                    </>
                  ) : (
                    <>
                      <span>{mode === 'login' ? 'Authenticate Console' : 'Initialize Workspace'}</span>
                      <ArrowRight className="w-4 h-4 group-hover:translate-x-1 transition-transform duration-300" />
                    </>
                  )}
                </button>
              </div>
            </form>

            {/* Divider */}
            <div className="relative my-5 flex items-center justify-center">
              <div className="absolute inset-0 flex items-center">
                <div className="w-full border-t border-white/[0.06]" />
              </div>
              <span className="relative bg-[#0a0a0a] px-3 font-mono text-[10px] uppercase tracking-widest text-zinc-500">
                Alternative Access
              </span>
            </div>

            {/* Google Sign-In & Guest */}
            <div className="space-y-3">
              {/* Google Sign-In Button */}
              <div className="flex justify-center">
                <div id="google-signin-button" className="google-btn-container" />
              </div>
              {googleError && (
                <p className="text-center text-[11px] font-mono text-zinc-500 px-2">
                  {googleError}
                </p>
              )}

              {/* Fallback Google button if GIS fails to load */}
              <noscript>
                <button
                  type="button"
                  disabled
                  className="w-full py-3 px-3 rounded-xl bg-white/[0.02] border border-white/[0.06] text-sm font-medium text-zinc-500 flex items-center justify-center gap-2"
                >
                  <svg className="w-4 h-4" viewBox="0 0 24 24" fill="none">
                    <path d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92a5.06 5.06 0 01-2.2 3.32v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.1z" fill="#4285F4"/>
                    <path d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" fill="#34A853"/>
                    <path d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z" fill="#FBBC05"/>
                    <path d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" fill="#EA4335"/>
                  </svg>
                  Continue with Google
                </button>
              </noscript>

              {/* Guest Mode */}
              <button
                type="button"
                onClick={() => loginAsGuest()}
                className="group w-full py-3 px-3 rounded-xl bg-white/[0.02] hover:bg-violet-500/10 border border-white/[0.06] hover:border-violet-500/30 transition-all duration-300 text-sm font-medium text-zinc-300 hover:text-violet-300 flex items-center justify-center gap-2"
              >
                <Terminal className="w-4 h-4 text-zinc-500 group-hover:text-violet-400 transition-colors" />
                Guest Mode
              </button>
            </div>

            {/* Encryption */}
            <div className="mt-5 flex items-center justify-center gap-2">
              <ShieldCheck className="w-3.5 h-3.5 text-zinc-600" />
              <p className="text-[11px] text-zinc-500">
                Encrypted end-to-end with zero-knowledge neural telemetry.
              </p>
            </div>
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer className={`relative z-10 w-full flex items-center justify-between px-6 sm:px-10 py-4 border-t border-white/[0.06] text-[10px] font-mono text-zinc-600 transition-all duration-700 delay-500 ${isLoaded ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-4'}`}>
        <div className="flex items-center gap-2">
          <span className="w-1.5 h-1.5 rounded-full bg-violet-500 animate-pulse" />
          AEVRIX AUTONOMOUS FRAMEWORK v2.4.0
        </div>
        <div className="flex items-center gap-6">
          <a href="#terms" className="hover:text-zinc-400 transition-colors">SECURITY PROTOCOLS</a>
          <a href="#privacy" className="hover:text-zinc-400 transition-colors">DATA ISOLATION</a>
          <a href="#support" className="hover:text-zinc-400 transition-colors">OPERATOR SUPPORT</a>
        </div>
      </footer>
    </div>
  );
}

export default AuthPage;
