import { useEffect, useState } from 'react'
import {
  AlertCircle,
  CheckCircle2,
  Clock,
  Loader2,
  Mail,
  RefreshCw,
  ShieldCheck,
} from 'lucide-react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import AuthLayout from '../components/AuthLayout'
import OtpCodeInput from '../components/OtpCodeInput'
import { extractErrorMessage, resendOtp, verifyEmailOtp } from '../services/api'

function formatTimer(totalSeconds) {
  const mins = Math.floor(totalSeconds / 60)
  const secs = totalSeconds % 60
  return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`
}

function VerifyOtpPage() {
  const location = useLocation()
  const navigate = useNavigate()
  const navState = location.state || {}

  const [email, setEmail] = useState(navState.email || '')
  const [otp, setOtp] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [resending, setResending] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState(navState.message || '')
  const [verified, setVerified] = useState(false)
  const [expiresLeft, setExpiresLeft] = useState(
    (navState.expiresInMinutes || 5) * 60
  )
  const [cooldownLeft, setCooldownLeft] = useState(
    navState.email ? navState.cooldownSeconds || 60 : 0
  )

  useEffect(() => {
    const interval = setInterval(() => {
      setExpiresLeft((prev) => (prev > 0 ? prev - 1 : 0))
      setCooldownLeft((prev) => (prev > 0 ? prev - 1 : 0))
    }, 1000)
    return () => clearInterval(interval)
  }, [])

  const handleVerify = async (event) => {
    event.preventDefault()
    setError('')
    setSuccess('')

    const cleanEmail = email.trim().toLowerCase()
    if (!cleanEmail) {
      setError('Please enter your registered email address.')
      return
    }
    if (otp.length !== 6) {
      setError('Please enter the complete 6-digit OTP code.')
      return
    }

    setSubmitting(true)
    try {
      const data = await verifyEmailOtp({ email: cleanEmail, otp })
      setVerified(true)
      setSuccess(data.message || 'Email verified successfully!')
      setTimeout(() => {
        navigate('/login', {
          state: { email: cleanEmail, verifiedMessage: data.message },
        })
      }, 1500)
    } catch (err) {
      setError(extractErrorMessage(err, 'OTP verification failed.'))
    } finally {
      setSubmitting(false)
    }
  }

  const handleResend = async () => {
    setError('')
    setSuccess('')
    const cleanEmail = email.trim().toLowerCase()
    if (!cleanEmail) {
      setError('Enter your email address first so we can resend your OTP.')
      return
    }

    setResending(true)
    try {
      const data = await resendOtp({
        email: cleanEmail,
        purpose: 'email_verification',
      })
      setOtp('')
      setExpiresLeft((data.expires_in_minutes || 5) * 60)
      setCooldownLeft(data.resend_cooldown_seconds || 60)
      setSuccess(data.message || 'A fresh 6-digit OTP has been sent.')
    } catch (err) {
      setError(extractErrorMessage(err, 'Could not resend OTP right now.'))
    } finally {
      setResending(false)
    }
  }

  return (
    <AuthLayout
      eyebrow="Email Verification"
      title="Enter Your 6-Digit OTP"
      subtitle="Check your inbox (and spam folder) for the verification code we sent by email."
      footer={
        <>
          Already verified?{' '}
          <Link to="/login" className="font-semibold text-amber-300 hover:text-amber-200">
            Back to Login
          </Link>
        </>
      }
    >
      <form onSubmit={handleVerify} className="space-y-5">
        {error && (
          <div
            role="alert"
            className="flex items-start gap-2.5 rounded-xl border border-rose-500/35 bg-rose-500/10 p-3.5 text-sm text-rose-200"
          >
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-400" />
            <span>{error}</span>
          </div>
        )}

        {success && (
          <div className="flex items-start gap-2.5 rounded-xl border border-emerald-500/35 bg-emerald-500/10 p-3.5 text-sm text-emerald-200">
            <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
            <span>{success}</span>
          </div>
        )}

        <div>
          <label
            htmlFor="verify-email"
            className="mb-1.5 block text-xs font-medium uppercase tracking-wider text-zinc-400"
          >
            Registered Email
          </label>
          <div className="relative">
            <Mail className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-zinc-500" />
            <input
              id="verify-email"
              type="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              placeholder="you@example.com"
              required
              disabled={verified}
              className="w-full rounded-xl border border-white/10 bg-[#080a11] py-3 pl-10 pr-4 text-sm text-white placeholder-zinc-600 transition focus:border-amber-400/60 focus:outline-none focus:ring-2 focus:ring-amber-400/20 disabled:opacity-60"
            />
          </div>
        </div>

        <div>
          <div className="mb-2 flex items-center justify-between text-xs">
            <span className="font-medium uppercase tracking-wider text-zinc-400">
              Verification Code
            </span>
            <span
              className={`inline-flex items-center gap-1 font-mono ${
                expiresLeft > 0 ? 'text-amber-300' : 'text-rose-400'
              }`}
            >
              <Clock className="h-3.5 w-3.5" />
              {expiresLeft > 0 ? `Expires in ${formatTimer(expiresLeft)}` : 'Expired'}
            </span>
          </div>

          <OtpCodeInput value={otp} onChange={setOtp} disabled={verified || submitting} />
        </div>

        <button
          type="submit"
          disabled={submitting || verified}
          className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-amber-400 to-rose-500 px-5 py-3 text-sm font-semibold text-zinc-950 shadow-lg shadow-amber-500/20 transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {submitting ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" />
              Verifying OTP…
            </>
          ) : verified ? (
            <>
              <CheckCircle2 className="h-4 w-4" />
              Verified! Redirecting…
            </>
          ) : (
            <>
              <ShieldCheck className="h-4 w-4" />
              Verify Email
            </>
          )}
        </button>

        <div className="flex items-center justify-center pt-1">
          <button
            type="button"
            onClick={handleResend}
            disabled={resending || cooldownLeft > 0 || verified}
            className="inline-flex items-center gap-1.5 text-xs font-medium text-zinc-300 transition hover:text-amber-300 disabled:cursor-not-allowed disabled:text-zinc-500"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${resending ? 'animate-spin' : ''}`} />
            {cooldownLeft > 0
              ? `Resend OTP in ${cooldownLeft}s`
              : resending
                ? 'Sending new OTP…'
                : 'Resend OTP code'}
          </button>
        </div>
      </form>
    </AuthLayout>
  )
}

export default VerifyOtpPage
