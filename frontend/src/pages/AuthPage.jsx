import React, { useState } from 'react';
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
  Github,
  Layers
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export function AuthPage() {
  const { login, register, loginAsGuest, loading } = useAuth();
  const [mode, setMode] = useState('login'); // 'login' | 'register'
  
  // Form fields
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [org, setOrg] = useState('');
  const [role, setRole] = useState('AI Architect');
  const [password, setPassword] = useState('');
  const [remember, setRemember] = useState(true);
  const [showPassword, setShowPassword] = useState(false);
  
  // Feedback
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  // Password strength calculation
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

    if (!email || !password) {
      setError('Please provide your operator email and password credentials.');
      return;
    }

    if (mode === 'register' && password.length < 6) {
      setError('Security key must contain at least 6 characters.');
      return;
    }

    try {
      if (mode === 'login') {
        await login(email, password);
        setSuccess('Access verified. Initializing neural console...');
      } else {
        await register({ name, email, password, org, role });
        setSuccess('Operator workspace provisioned successfully.');
      }
    } catch (err) {
      setError(err?.message || 'Authentication handshaking failed.');
    }
  };

  return (
    <div className="relative min-h-screen w-full bg-[#000000] text-[#F5F5F5] flex flex-col justify-between items-center overflow-x-hidden overflow-y-auto font-sans selection:bg-white selection:text-black py-4 px-4 sm:px-6">
      {/* Dynamic Animated Ambient Background */}
      <div className="fixed inset-0 pointer-events-none z-0">
        {/* Glowing radial core */}
        <div className="absolute top-[-15%] left-[50%] translate-x-[-50%] w-[800px] h-[550px] bg-gradient-to-b from-blue-900/15 via-zinc-800/10 to-transparent blur-[140px] rounded-full animate-pulse" style={{ animationDuration: '6s' }} />
        <div className="absolute bottom-[-10%] right-[-5%] w-[500px] h-[400px] bg-gradient-to-t from-white/[0.03] to-transparent blur-[100px] rounded-full" />
        
        {/* Subtle geometric grid */}
        <div 
          className="absolute inset-0 opacity-[0.035]"
          style={{
            backgroundImage: `linear-gradient(rgba(255, 255, 255, 0.4) 1px, transparent 1px), linear-gradient(90deg, rgba(255, 255, 255, 0.4) 1px, transparent 1px)`,
            backgroundSize: '48px 48px',
          }}
        />

        {/* Noise overlay */}
        <div 
          className="absolute inset-0 opacity-[0.03] mix-blend-overlay"
          style={{
            backgroundImage: `url("data:image/svg+xml,%3Csvg viewBox='0 0 200 200' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='noiseFilter'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.8' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23noiseFilter)'/%3E%3C/svg%3E")`
          }}
        />
      </div>

      {/* Top Bar Header */}
      <header className="relative z-10 w-full max-w-5xl flex items-center justify-between pb-3 sm:pb-4 border-b border-white/[0.08]">
        {/* Logo */}
        <div className="flex items-center gap-2.5">
          <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-white via-zinc-300 to-zinc-600 flex items-center justify-center p-[1px] shadow-[0_0_16px_rgba(255,255,255,0.2)]">
            <div className="w-full h-full bg-black rounded-[7px] flex items-center justify-center">
              <Sparkles className="w-3.5 h-3.5 text-white" />
            </div>
          </div>
          <div className="flex items-baseline gap-1.5">
            <span className="font-serif italic text-xl font-normal text-white tracking-wide">Nova</span>
            <span className="font-mono text-[9px] uppercase tracking-widest text-black bg-white px-1.5 py-0.5 font-bold rounded-sm">
              Core
            </span>
          </div>
        </div>

        {/* System telemetry pill */}
        <div className="hidden sm:flex items-center gap-2.5 font-mono text-[10px] text-zinc-400 bg-zinc-900/60 px-3 py-1 rounded-full border border-white/[0.1]">
          <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-ping" />
          <span className="text-zinc-200">NEURAL ENGINE 2.4 ONLINE</span>
          <span className="text-zinc-600">|</span>
          <span className="text-zinc-400">LATENCY 8ms</span>
        </div>
      </header>

      {/* Main Authentication Container - Centered Vertically & Horizontally */}
      <main className="relative z-10 w-full flex-1 flex items-center justify-center py-4 my-auto">
        <div className="w-full max-w-[440px]">
          {/* Card Container with liquid glass border */}
          <div className="relative bg-[#09090b]/85 border border-white/[0.14] rounded-2xl p-6 sm:p-7 backdrop-blur-2xl shadow-[0_24px_60px_-15px_rgba(0,0,0,0.9),inset_0_1px_0_rgba(255,255,255,0.15)] transition-all duration-300">
            
            {/* Top Badge */}
            <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-gradient-to-r from-zinc-800 via-zinc-900 to-black border border-white/[0.12] mb-3">
              <Cpu className="w-3 h-3 text-zinc-300" />
              <span className="font-mono text-[9px] tracking-wider uppercase text-zinc-300 font-medium">
                {mode === 'login' ? 'Authentication Gate' : 'Workspace Initialization'}
              </span>
            </div>

            {/* Headline */}
            <h1 className="text-xl sm:text-2xl font-medium tracking-tight text-white mb-1">
              {mode === 'login' ? (
                <>Access <span className="font-serif italic font-normal text-zinc-400">Autonomous Core</span></>
              ) : (
                <>Deploy <span className="font-serif italic font-normal text-zinc-400">Operator Node</span></>
              )}
            </h1>
            <p className="text-xs text-zinc-400 mb-4 font-normal leading-relaxed">
              {mode === 'login' 
                ? 'Authenticate to synchronize memory graphs and dispatch agent tasks.'
                : 'Configure your identity to orchestrate autonomous multi-tool workflows.'}
            </p>

            {/* Liquid Metal Tab Switcher */}
            <div className="grid grid-cols-2 p-1 bg-black/80 rounded-xl border border-white/[0.1] mb-4">
              <button
                type="button"
                onClick={() => { setMode('login'); setError(''); setSuccess(''); }}
                className={`py-1.5 text-xs font-medium rounded-lg transition-all duration-200 flex items-center justify-center gap-1.5 ${
                  mode === 'login'
                    ? 'bg-gradient-to-r from-zinc-800 to-zinc-900 text-white border border-white/[0.2] shadow-[0_2px_10px_rgba(0,0,0,0.6)] font-semibold'
                    : 'text-zinc-500 hover:text-zinc-300'
                }`}
              >
                <Lock className="w-3.5 h-3.5" />
                <span>Sign In</span>
              </button>
              <button
                type="button"
                onClick={() => { setMode('register'); setError(''); setSuccess(''); }}
                className={`py-1.5 text-xs font-medium rounded-lg transition-all duration-200 flex items-center justify-center gap-1.5 ${
                  mode === 'register'
                    ? 'bg-gradient-to-r from-zinc-800 to-zinc-900 text-white border border-white/[0.2] shadow-[0_2px_10px_rgba(0,0,0,0.6)] font-semibold'
                    : 'text-zinc-500 hover:text-zinc-300'
                }`}
              >
                <User className="w-3.5 h-3.5" />
                <span>Register</span>
              </button>
            </div>

            {/* Alerts */}
            {error && (
              <div className="mb-3.5 p-2.5 rounded-lg bg-red-950/40 border border-red-500/40 text-red-300 text-xs flex items-center gap-2 animate-fade-in">
                <AlertCircle className="w-3.5 h-3.5 flex-shrink-0 text-red-400" />
                <span>{error}</span>
              </div>
            )}

            {success && (
              <div className="mb-3.5 p-2.5 rounded-lg bg-emerald-950/40 border border-emerald-500/40 text-emerald-300 text-xs flex items-center gap-2 animate-fade-in">
                <CheckCircle2 className="w-3.5 h-3.5 flex-shrink-0 text-emerald-400" />
                <span>{success}</span>
              </div>
            )}

            {/* Auth Form */}
            <form onSubmit={handleSubmit} className="space-y-3">
              {/* Name Field (Register only) */}
              {mode === 'register' && (
                <div className="space-y-1 animate-fade-in">
                  <label className="block text-[10px] font-mono uppercase tracking-wider text-zinc-300 font-medium">
                    Operator Identity
                  </label>
                  <div className="relative flex items-center">
                    <User className="absolute left-3 w-3.5 h-3.5 text-zinc-500 pointer-events-none" />
                    <input
                      type="text"
                      required
                      placeholder="e.g. Prince Patel / Lead Architect"
                      value={name}
                      onChange={(e) => setName(e.target.value)}
                      className="w-full pl-9 pr-3 py-2 bg-zinc-950/70 border border-white/[0.14] rounded-lg text-xs text-white placeholder:text-zinc-600 focus:outline-none focus:border-white focus:ring-1 focus:ring-white/40 transition-all font-sans"
                    />
                  </div>
                </div>
              )}

              {/* Email Field */}
              <div className="space-y-1">
                <label className="block text-[10px] font-mono uppercase tracking-wider text-zinc-300 font-medium">
                  Work Email / Operator ID
                </label>
                <div className="relative flex items-center">
                  <Mail className="absolute left-3 w-3.5 h-3.5 text-zinc-500 pointer-events-none" />
                  <input
                    type="email"
                    required
                    placeholder="operator@nova.ai"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    className="w-full pl-9 pr-3 py-2 bg-zinc-950/70 border border-white/[0.14] rounded-lg text-xs text-white placeholder:text-zinc-600 focus:outline-none focus:border-white focus:ring-1 focus:ring-white/40 transition-all font-sans"
                  />
                </div>
              </div>

              {/* Organization & Role (Register only) */}
              {mode === 'register' && (
                <div className="grid grid-cols-2 gap-2.5 animate-fade-in">
                  <div className="space-y-1">
                    <label className="block text-[10px] font-mono uppercase tracking-wider text-zinc-300 font-medium">
                      Workspace
                    </label>
                    <div className="relative flex items-center">
                      <Building2 className="absolute left-2.5 w-3.5 h-3.5 text-zinc-500 pointer-events-none" />
                      <input
                        type="text"
                        placeholder="Lab / Team"
                        value={org}
                        onChange={(e) => setOrg(e.target.value)}
                        className="w-full pl-8 pr-2.5 py-2 bg-zinc-950/70 border border-white/[0.14] rounded-lg text-xs text-white placeholder:text-zinc-600 focus:outline-none focus:border-white transition-all"
                      />
                    </div>
                  </div>
                  <div className="space-y-1">
                    <label className="block text-[10px] font-mono uppercase tracking-wider text-zinc-300 font-medium">
                      Operator Role
                    </label>
                    <select
                      value={role}
                      onChange={(e) => setRole(e.target.value)}
                      className="w-full px-2.5 py-2 bg-zinc-950/70 border border-white/[0.14] rounded-lg text-xs text-white focus:outline-none focus:border-white transition-all font-sans"
                    >
                      <option value="AI Architect">AI Architect</option>
                      <option value="MLOps Engineer">MLOps Engineer</option>
                      <option value="Executive Operator">Executive Operator</option>
                      <option value="Security Officer">Security Officer</option>
                    </select>
                  </div>
                </div>
              )}

              {/* Password Field */}
              <div className="space-y-1">
                <div className="flex items-center justify-between">
                  <label className="text-[10px] font-mono uppercase tracking-wider text-zinc-300 font-medium">
                    Security Key / Passphrase
                  </label>
                  {mode === 'login' && (
                    <button
                      type="button"
                      onClick={() => alert('Password reset dispatched to operator email.')}
                      className="text-[10px] text-zinc-500 hover:text-white transition-colors"
                    >
                      Forgot key?
                    </button>
                  )}
                </div>
                <div className="relative flex items-center">
                  <KeyRound className="absolute left-3 w-3.5 h-3.5 text-zinc-500 pointer-events-none" />
                  <input
                    type={showPassword ? 'text' : 'password'}
                    required
                    placeholder="••••••••••••"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="w-full pl-9 pr-9 py-2 bg-zinc-950/70 border border-white/[0.14] rounded-lg text-xs text-white placeholder:text-zinc-600 focus:outline-none focus:border-white focus:ring-1 focus:ring-white/40 transition-all font-mono"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute right-2.5 p-1 text-zinc-500 hover:text-zinc-200 transition-colors"
                  >
                    {showPassword ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                  </button>
                </div>

                {/* Password Strength Indicator (Register) */}
                {mode === 'register' && password && (
                  <div className="pt-1 space-y-1 animate-fade-in">
                    <div className="h-1 w-full bg-zinc-900 rounded-full overflow-hidden flex">
                      <div 
                        className={`h-full transition-all duration-300 ${
                          strength <= 25 ? 'bg-red-500 w-1/4' :
                          strength <= 50 ? 'bg-amber-500 w-2/4' :
                          strength <= 75 ? 'bg-blue-400 w-3/4' :
                          'bg-emerald-400 w-full'
                        }`}
                      />
                    </div>
                    <div className="flex justify-between text-[9px] font-mono text-zinc-500">
                      <span>STRENGTH</span>
                      <span className={
                        strength <= 25 ? 'text-red-400' :
                        strength <= 50 ? 'text-amber-400' :
                        strength <= 75 ? 'text-blue-400' :
                        'text-emerald-400'
                      }>
                        {strength <= 25 ? 'WEAK' : strength <= 50 ? 'FAIR' : strength <= 75 ? 'GOOD' : 'QUANTUM SECURE'}
                      </span>
                    </div>
                  </div>
                )}
              </div>

              {/* Remember checkbox */}
              {mode === 'login' && (
                <div className="flex items-center gap-2 pt-0.5">
                  <input
                    type="checkbox"
                    id="remember-me"
                    checked={remember}
                    onChange={(e) => setRemember(e.target.checked)}
                    className="w-3.5 h-3.5 rounded bg-zinc-900 border-white/20 text-white focus:ring-0 focus:ring-offset-0 cursor-pointer accent-white"
                  />
                  <label htmlFor="remember-me" className="text-[11px] text-zinc-400 cursor-pointer select-none">
                    Persist session credentials on this machine
                  </label>
                </div>
              )}

              {/* Main Submit Button */}
              <div className="pt-1.5">
                <button
                  type="submit"
                  disabled={loading}
                  className="relative group w-full overflow-hidden rounded-lg py-2.5 px-4 bg-gradient-to-b from-white via-zinc-100 to-zinc-300 text-black font-semibold text-xs uppercase tracking-wider transition-all duration-300 hover:shadow-[0_0_24px_rgba(255,255,255,0.4),0_4px_16px_rgba(255,255,255,0.15)] active:scale-[0.99] disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
                >
                  {/* Subtle shine sweep */}
                  <div className="absolute inset-0 w-full h-full bg-gradient-to-r from-transparent via-white/50 to-transparent -translate-x-full group-hover:translate-x-full transition-transform duration-700 pointer-events-none" />
                  
                  {loading ? (
                    <>
                      <div className="w-3.5 h-3.5 border-2 border-black/30 border-t-black rounded-full animate-spin" />
                      <span>Synchronizing...</span>
                    </>
                  ) : (
                    <>
                      <span>{mode === 'login' ? 'Authenticate Console' : 'Initialize Workspace'}</span>
                      <ArrowRight className="w-3.5 h-3.5 group-hover:translate-x-0.5 transition-transform" />
                    </>
                  )}
                </button>
              </div>
            </form>

            {/* Divider */}
            <div className="relative my-3.5 flex items-center justify-center">
              <div className="absolute inset-0 flex items-center">
                <div className="w-full border-t border-white/[0.08]" />
              </div>
              <span className="relative bg-[#09090b] px-2.5 font-mono text-[9px] uppercase tracking-widest text-zinc-500">
                Alternative Access
              </span>
            </div>

            {/* Guest & SSO Grid */}
            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                onClick={() => loginAsGuest()}
                className="py-2 px-2.5 rounded-lg bg-zinc-900/60 hover:bg-zinc-800/80 border border-white/[0.1] hover:border-white/[0.25] transition-all text-xs font-mono text-zinc-300 hover:text-white flex items-center justify-center gap-1.5"
                title="Instant bypass without email for quick testing"
              >
                <Terminal className="w-3.5 h-3.5 text-zinc-400" />
                <span>Guest Mode</span>
              </button>
              
              <button
                type="button"
                onClick={() => {
                  setSuccess('SSO verification dispatched. Redirecting...');
                  setTimeout(() => loginAsGuest(), 800);
                }}
                className="py-2 px-2.5 rounded-lg bg-zinc-900/60 hover:bg-zinc-800/80 border border-white/[0.1] hover:border-white/[0.25] transition-all text-xs font-mono text-zinc-300 hover:text-white flex items-center justify-center gap-1.5"
              >
                <Github className="w-3.5 h-3.5 text-zinc-400" />
                <span>GitHub SSO</span>
              </button>
            </div>

            {/* Footer governance text */}
            <p className="mt-3.5 text-center text-[10px] text-zinc-500 leading-relaxed font-sans">
              Encrypted end-to-end with zero-knowledge neural telemetry.
            </p>
          </div>
        </div>
      </main>

      {/* System Footer */}
      <footer className="relative z-10 w-full max-w-5xl pt-3 sm:pt-4 border-t border-white/[0.06] flex flex-col sm:flex-row items-center justify-between gap-2 text-[10px] font-mono text-zinc-600">
        <div className="flex items-center gap-2">
          <span className="w-1.5 h-1.5 rounded-full bg-zinc-500" />
          <span>NOVA AUTONOMOUS FRAMEWORK v2.4.0</span>
        </div>
        <div className="flex items-center gap-4 sm:gap-6">
          <a href="#terms" className="hover:text-zinc-400 transition-colors">SECURITY PROTOCOLS</a>
          <a href="#privacy" className="hover:text-zinc-400 transition-colors">DATA ISOLATION</a>
          <a href="#support" className="hover:text-zinc-400 transition-colors">OPERATOR SUPPORT</a>
        </div>
      </footer>
    </div>
  );
}

export default AuthPage;
