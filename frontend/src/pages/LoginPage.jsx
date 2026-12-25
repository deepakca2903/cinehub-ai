import { useState } from 'react'
import {
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  Loader2,
  LogIn,
  Mail,
} from 'lucide-react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import AuthLayout from '../components/AuthLayout'
import PasswordInput from '../components/PasswordInput'
import { useAuth } from '../context/AuthContext'
import { extractErrorMessage, extractErrorType, loginUser } from '../services/api'

function LoginPage() {
  const navigate = useNavigate()
  const location = useLocation()
  const { login } = useAuth()
  const navState = location.state || {}

  const [email, setEmail] = useState(navState.email || '')
  const [password, setPassword] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [needsVerification, setNeedsVerification] = useState(false)
  const infoMessage = navState.verifiedMessage || navState.resetMessage || ''

  const handleSubmit = async (event) => {
    event.preventDefault()
    setError('')
    setNeedsVerification(false)

    const cleanEmail = email.trim().toLowerCase()
    setSubmitting(true)
    try {
      const data = await loginUser({ email: cleanEmail, password })
      login(data.access_token, data.user)
      const destination = navState.from || '/profile'
      navigate(destination, { replace: true })
    } catch (err) {
      if (extractErrorType(err) === 'email_not_verified') {
        setNeedsVerification(true)
      }
      setError(extractErrorMessage(err, 'Login failed. Please check your credentials.'))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <AuthLayout
      eyebrow="Welcome Back"
      title="Log In to CineHub AI"
      subtitle="Access your protected profile and verified CineHub AI account."
      footer={
        <>
          Don&apos;t have an account yet?{' '}
          <Link to="/register" className="font-semibold text-amber-300 hover:text-amber-200">
            Create an account
          </Link>
        </>
      }
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {infoMessage && !error && (
          <div className="flex items-start gap-2.5 rounded-xl border border-emerald-500/35 bg-emerald-500/10 p-3.5 text-sm text-emerald-200">
            <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
            <span>{infoMessage}</span>
          </div>
        )}

        {error && (
          <div
            role="alert"
            className="flex flex-col gap-2 rounded-xl border border-rose-500/35 bg-rose-500/10 p-3.5 text-sm text-rose-200"
          >
            <div className="flex items-start gap-2.5">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-400" />
              <span>{error}</span>
            </div>
            {needsVerification && (
              <Link
                to="/verify-otp"
                state={{ email: email.trim().toLowerCase() }}
                className="ml-6 inline-flex w-fit items-center gap-1 text-xs font-semibold text-amber-300 hover:text-amber-200"
              >
                Verify Email with OTP
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            )}
          </div>
        )}

        <div>
          <label
            htmlFor="login-email"
            className="mb-1.5 block text-xs font-medium uppercase tracking-wider text-zinc-400"
          >
            Email Address
          </label>
          <div className="relative">
            <Mail className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-zinc-500" />
            <input
              id="login-email"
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
          id="login-password"
          label="Password"
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          placeholder="Enter your password"
          autoComplete="current-password"
        />

        <div className="flex justify-end">
          <Link
            to="/forgot-password"
            state={{ email: email.trim().toLowerCase() }}
            className="text-xs font-medium text-amber-300 transition hover:text-amber-200"
          >
            Forgot password?
          </Link>
        </div>

        <button
          type="submit"
          disabled={submitting}
          className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-amber-400 to-rose-500 px-5 py-3 text-sm font-semibold text-zinc-950 shadow-lg shadow-amber-500/20 transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {submitting ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" />
              Signing In…
            </>
          ) : (
            <>
              <LogIn className="h-4 w-4" />
              Sign In
            </>
          )}
        </button>
      </form>
    </AuthLayout>
  )
}

export default LoginPage
