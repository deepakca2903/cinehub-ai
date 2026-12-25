import { useEffect, useState } from 'react'
import {
  AlertCircle,
  CheckCircle2,
  Clock,
  KeyRound,
  Loader2,
  Mail,
  RefreshCw,
  Send,
} from 'lucide-react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import AuthLayout from '../components/AuthLayout'
import OtpCodeInput from '../components/OtpCodeInput'
import PasswordInput from '../components/PasswordInput'
import {
  extractErrorMessage,
  requestPasswordReset,
  resetPasswordWithOtp,
} from '../services/api'

function formatTimer(totalSeconds) {
  const mins = Math.floor(totalSeconds / 60)
  const secs = totalSeconds % 60
  return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`
}

function ForgotPasswordPage() {
  const location = useLocation()
  const navigate = useNavigate()

  const [step, setStep] = useState('request') // 'request' | 'reset'
  const [email, setEmail] = useState(location.state?.email || '')
  const [otp, setOtp] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [resending, setResending] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [expiresLeft, setExpiresLeft] = useState(0)
  const [cooldownLeft, setCooldownLeft] = useState(0)

  useEffect(() => {
    const interval = setInterval(() => {
      setExpiresLeft((prev) => (prev > 0 ? prev - 1 : 0))
      setCooldownLeft((prev) => (prev > 0 ? prev - 1 : 0))
    }, 1000)
    return () => clearInterval(interval)
  }, [])

  const handleRequestOtp = async (event) => {
    event.preventDefault()
    setError('')
    setMessage('')

    const cleanEmail = email.trim().toLowerCase()
    setSubmitting(true)
    try {
      const data = await requestPasswordReset({ email: cleanEmail })
      setStep('reset')
      setExpiresLeft((data.expires_in_minutes || 5) * 60)
      setCooldownLeft(data.resend_cooldown_seconds || 60)
      setMessage(data.message)
    } catch (err) {
      setError(extractErrorMessage(err, 'Could not send reset OTP.'))
    } finally {
      setSubmitting(false)
    }
  }

  const handleResend = async () => {
    setError('')
    setMessage('')
    setResending(true)
    try {
      const data = await requestPasswordReset({ email: email.trim().toLowerCase() })
      setOtp('')
      setExpiresLeft((data.expires_in_minutes || 5) * 60)
      setCooldownLeft(data.resend_cooldown_seconds || 60)
      setMessage('If an account exists, a new 6-digit OTP has been sent.')
    } catch (err) {
      setError(extractErrorMessage(err, 'Could not resend reset OTP.'))
    } finally {
      setResending(false)
    }
  }

  const handleResetPassword = async (event) => {
    event.preventDefault()
    setError('')
    setMessage('')

    if (otp.length !== 6) {
      setError('Please enter the 6-digit OTP code from your email.')
      return
    }
    if (
      newPassword.length < 8 ||
      !/[A-Z]/.test(newPassword) ||
      !/[a-z]/.test(newPassword) ||
      !/\d/.test(newPassword)
    ) {
      setError(
        'Password must be at least 8 characters and include uppercase, lowercase, and a number.'
      )
      return
    }
    if (newPassword !== confirmPassword) {
      setError('Passwords do not match.')
      return
    }

    setSubmitting(true)
    try {
      const data = await resetPasswordWithOtp({
        email: email.trim().toLowerCase(),
        otp,
        newPassword,
      })
      navigate('/login', {
        state: {
          email: email.trim().toLowerCase(),
          resetMessage: data.message,
        },
      })
    } catch (err) {
      setError(extractErrorMessage(err, 'Could not reset password.'))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <AuthLayout
      eyebrow="Password Recovery"
      title={step === 'request' ? 'Forgot Password?' : 'Reset Your Password'}
      subtitle={
        step === 'request'
          ? 'Enter your email and we will send a 6-digit OTP code that expires in 5 minutes.'
          : 'Enter the 6-digit OTP sent to your email and choose a new password.'
      }
      footer={
        <>
          Remember your password?{' '}
          <Link to="/login" className="font-semibold text-amber-300 hover:text-amber-200">
            Log in
          </Link>
        </>
      }
    >
      {error && (
        <div
          role="alert"
          className="mb-4 flex items-start gap-2.5 rounded-xl border border-rose-500/35 bg-rose-500/10 p-3.5 text-sm text-rose-200"
        >
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-400" />
          <span>{error}</span>
        </div>
      )}

      {message && (
        <div className="mb-4 flex items-start gap-2.5 rounded-xl border border-emerald-500/35 bg-emerald-500/10 p-3.5 text-sm text-emerald-200">
          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
          <span>{message}</span>
        </div>
      )}

      {step === 'reset' && (
        <div className="mb-4 rounded-xl border border-white/[0.08] bg-white/[0.03] p-3.5 text-xs leading-relaxed text-zinc-400">
          Check the inbox, Spam, and Promotions folders for <span className="font-medium text-zinc-200">{email.trim()}</span>. For account privacy, this page shows the same confirmation when an email is not registered; in that case, no OTP is sent. If the address is correct and registered but no message arrives, the hosted backend’s SMTP settings need checking.
        </div>
      )}

      {step === 'request' ? (
        <form onSubmit={handleRequestOtp} className="space-y-4">
          <div>
            <label
              htmlFor="forgot-email"
              className="mb-1.5 block text-xs font-medium uppercase tracking-wider text-zinc-400"
            >
              Email Address
            </label>
            <div className="relative">
              <Mail className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-zinc-500" />
              <input
                id="forgot-email"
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

          <button
            type="submit"
            disabled={submitting}
            className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-amber-400 to-rose-500 px-5 py-3 text-sm font-semibold text-zinc-950 shadow-lg shadow-amber-500/20 transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {submitting ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                Sending Reset OTP…
              </>
            ) : (
              <>
                <Send className="h-4 w-4" />
                Send Reset OTP
              </>
            )}
          </button>
        </form>
      ) : (
        <form onSubmit={handleResetPassword} className="space-y-4">
          <div>
            <div className="mb-2 flex items-center justify-between text-xs">
              <span className="font-medium uppercase tracking-wider text-zinc-400">
                6-Digit Reset OTP
              </span>
              <span
                className={`inline-flex items-center gap-1 font-mono ${
                  expiresLeft > 0 ? 'text-amber-300' : 'text-rose-400'
                }`}
              >
                <Clock className="h-3.5 w-3.5" />
                {expiresLeft > 0 ? formatTimer(expiresLeft) : 'Expired'}
              </span>
            </div>
            <OtpCodeInput value={otp} onChange={setOtp} disabled={submitting} />
          </div>

          <PasswordInput
            id="reset-new-password"
            label="New Password"
            value={newPassword}
            onChange={(event) => setNewPassword(event.target.value)}
            placeholder="Min 8 chars, upper, lower & number"
            autoComplete="new-password"
          />

          <PasswordInput
            id="reset-confirm-password"
            label="Confirm New Password"
            value={confirmPassword}
            onChange={(event) => setConfirmPassword(event.target.value)}
            placeholder="Re-enter your new password"
            autoComplete="new-password"
          />

          <button
            type="submit"
            disabled={submitting}
            className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-amber-400 to-rose-500 px-5 py-3 text-sm font-semibold text-zinc-950 shadow-lg shadow-amber-500/20 transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {submitting ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                Updating Password…
              </>
            ) : (
              <>
                <KeyRound className="h-4 w-4" />
                Reset Password
              </>
            )}
          </button>

          <div className="flex items-center justify-between pt-1 text-xs">
            <button
              type="button"
              onClick={() => {
                setStep('request')
                setOtp('')
                setError('')
                setMessage('')
              }}
              className="text-zinc-400 transition hover:text-zinc-200"
            >
              Change email
            </button>
            <button
              type="button"
              onClick={handleResend}
              disabled={resending || cooldownLeft > 0}
              className="inline-flex items-center gap-1.5 font-medium text-amber-300 transition hover:text-amber-200 disabled:cursor-not-allowed disabled:text-zinc-500"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${resending ? 'animate-spin' : ''}`} />
              {cooldownLeft > 0 ? `Resend in ${cooldownLeft}s` : 'Resend OTP'}
            </button>
          </div>
        </form>
      )}
    </AuthLayout>
  )
}

export default ForgotPasswordPage
