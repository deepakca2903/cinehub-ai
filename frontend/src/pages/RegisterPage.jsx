import { useState } from 'react'
import { AlertCircle, CheckCircle2, Loader2, Mail, User, ArrowRight } from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'
import AuthLayout from '../components/AuthLayout'
import PasswordInput from '../components/PasswordInput'
import { extractErrorMessage, extractErrorType, registerUser } from '../services/api'

function getPasswordChecks(password) {
  return [
    { label: 'At least 8 characters', met: password.length >= 8 },
    { label: 'One uppercase letter (A–Z)', met: /[A-Z]/.test(password) },
    { label: 'One lowercase letter (a–z)', met: /[a-z]/.test(password) },
    { label: 'One number (0–9)', met: /\d/.test(password) },
  ]
}

function RegisterPage() {
  const navigate = useNavigate()
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [pendingEmail, setPendingEmail] = useState('')

  const checks = getPasswordChecks(password)
  const allChecksMet = checks.every((c) => c.met)

  const handleSubmit = async (event) => {
    event.preventDefault()
    setError('')
    setPendingEmail('')

    const cleanName = name.trim()
    const cleanEmail = email.trim().toLowerCase()

    if (cleanName.length < 2) {
      setError('Please enter your full name (at least 2 characters).')
      return
    }
    if (!allChecksMet) {
      setError('Please make sure your password meets all requirements below.')
      return
    }
    if (password !== confirmPassword) {
      setError('Passwords do not match.')
      return
    }

    setSubmitting(true)
    try {
      const data = await registerUser({
        name: cleanName,
        email: cleanEmail,
        password,
      })
      navigate('/verify-otp', {
        state: {
          email: data.email || cleanEmail,
          expiresInMinutes: data.expires_in_minutes || 5,
          cooldownSeconds: data.resend_cooldown_seconds || 60,
          message: data.message,
        },
      })
    } catch (err) {
      const type = extractErrorType(err)
      if (type === 'email_pending_verification') {
        setPendingEmail(cleanEmail)
      }
      setError(extractErrorMessage(err, 'Registration failed. Please try again.'))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <AuthLayout
      eyebrow="Create Account"
      title="Join CineHub AI"
      subtitle="Register with your email to receive a 6-digit verification OTP."
      footer={
        <>
          Already have an account?{' '}
          <Link to="/login" className="font-semibold text-amber-300 hover:text-amber-200">
            Log in
          </Link>
        </>
      }
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && (
          <div
            role="alert"
            className="flex flex-col gap-2 rounded-xl border border-rose-500/35 bg-rose-500/10 p-3.5 text-sm text-rose-200"
          >
            <div className="flex items-start gap-2.5">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-400" />
              <span>{error}</span>
            </div>
            {pendingEmail && (
              <Link
                to="/verify-otp"
                state={{ email: pendingEmail }}
                className="ml-6 inline-flex w-fit items-center gap-1 text-xs font-semibold text-amber-300 hover:text-amber-200"
              >
                Verify email now
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            )}
          </div>
        )}

        <div>
          <label
            htmlFor="register-name"
            className="mb-1.5 block text-xs font-medium uppercase tracking-wider text-zinc-400"
          >
            Full Name
          </label>
          <div className="relative">
            <User className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-zinc-500" />
            <input
              id="register-name"
              type="text"
              value={name}
              onChange={(event) => setName(event.target.value)}
              placeholder="Alex Mercer"
              autoComplete="name"
              required
              className="w-full rounded-xl border border-white/10 bg-[#080a11] py-3 pl-10 pr-4 text-sm text-white placeholder-zinc-600 transition focus:border-amber-400/60 focus:outline-none focus:ring-2 focus:ring-amber-400/20"
            />
          </div>
        </div>

        <div>
          <label
            htmlFor="register-email"
            className="mb-1.5 block text-xs font-medium uppercase tracking-wider text-zinc-400"
          >
            Email Address
          </label>
          <div className="relative">
            <Mail className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-zinc-500" />
            <input
              id="register-email"
              type="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              placeholder="you@example.com"
              autoComplete="email"
              required
              className="w-full rounded-xl border border-white/10 bg-[#080a11] py-3 pl-10 pr-4 text-sm text-white placeholder-zinc-600 transition focus:border-amber-400/60 focus:outline-none focus:ring-2 focus:ring-amber-400/20"
            />
          </div>
        </div>

        <PasswordInput
          id="register-password"
          label="Password"
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          placeholder="Create a strong password"
          autoComplete="new-password"
        />

        {/* Password strength checklist */}
        <ul className="grid grid-cols-1 gap-1.5 rounded-xl border border-white/[0.06] bg-white/[0.02] p-3 sm:grid-cols-2">
          {checks.map((check) => (
            <li
              key={check.label}
              className={`flex items-center gap-1.5 text-[11px] ${
                check.met ? 'text-emerald-300' : 'text-zinc-500'
              }`}
            >
              <CheckCircle2
                className={`h-3.5 w-3.5 shrink-0 ${
                  check.met ? 'text-emerald-400' : 'text-zinc-600'
                }`}
              />
              <span>{check.label}</span>
            </li>
          ))}
        </ul>

        <PasswordInput
          id="register-confirm-password"
          label="Confirm Password"
          value={confirmPassword}
          onChange={(event) => setConfirmPassword(event.target.value)}
          placeholder="Re-enter your password"
          autoComplete="new-password"
        />

        <button
          type="submit"
          disabled={submitting}
          className="mt-2 inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-amber-400 to-rose-500 px-5 py-3 text-sm font-semibold text-zinc-950 shadow-lg shadow-amber-500/20 transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {submitting ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" />
              Creating Account &amp; Sending OTP…
            </>
          ) : (
            <>
              Create Account
              <ArrowRight className="h-4 w-4" />
            </>
          )}
        </button>
      </form>
    </AuthLayout>
  )
}

export default RegisterPage
