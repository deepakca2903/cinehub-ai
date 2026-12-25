import { useState } from 'react'
import {
  BadgeCheck,
  CalendarDays,
  Film,
  LogOut,
  Mail,
  RefreshCw,
  ShieldCheck,
  UserCheck,
} from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

function getInitials(name = '') {
  return name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() || '')
    .join('')
}

function formatDate(isoString) {
  if (!isoString) return '—'
  const date = new Date(isoString)
  if (Number.isNaN(date.getTime())) return '—'
  return date.toLocaleDateString(undefined, {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
  })
}

function ProfilePage() {
  const { user, logout, refreshUser } = useAuth()
  const navigate = useNavigate()
  const [refreshing, setRefreshing] = useState(false)

  const handleLogout = () => {
    logout()
    navigate('/login', { replace: true })
  }

  const handleRefresh = async () => {
    setRefreshing(true)
    await refreshUser()
    setRefreshing(false)
  }

  return (
    <section className="mx-auto max-w-4xl px-4 py-14 sm:px-6 lg:px-8">
      <div className="overflow-hidden rounded-3xl border border-white/[0.08] bg-[#0e111b] shadow-2xl shadow-black/50">
        {/* Cinematic header banner */}
        <div className="relative border-b border-white/[0.08] bg-[radial-gradient(ellipse_at_top_right,_rgba(245,184,65,0.22)_0%,_rgba(225,29,72,0.14)_35%,_#0b0e16_100%)] px-6 py-10 sm:px-8">
          <div className="flex flex-col gap-5 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-center gap-4">
              <div className="flex h-16 w-16 shrink-0 items-center justify-center rounded-2xl bg-gradient-to-br from-amber-400 to-rose-600 p-[2px] shadow-xl shadow-amber-500/20 sm:h-20 sm:w-20">
                <div className="flex h-full w-full items-center justify-center rounded-[14px] bg-[#0c0e16] font-display text-2xl font-bold text-amber-300">
                  {getInitials(user?.name) || 'U'}
                </div>
              </div>

              <div>
                <div className="inline-flex items-center gap-1.5 rounded-full border border-emerald-500/30 bg-emerald-500/15 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-300">
                  <BadgeCheck className="h-3.5 w-3.5" />
                  Verified Account
                </div>
                <h1 className="mt-2 font-display text-2xl font-bold tracking-tight text-white sm:text-3xl">
                  {user?.name}
                </h1>
                <p className="mt-0.5 text-sm text-zinc-300">{user?.email}</p>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2.5">
              <button
                type="button"
                onClick={handleRefresh}
                disabled={refreshing}
                className="inline-flex items-center gap-1.5 rounded-full border border-white/12 bg-white/[0.06] px-4 py-2 text-xs font-medium text-zinc-200 transition hover:border-amber-400/40 hover:text-white disabled:opacity-60"
              >
                <RefreshCw className={`h-3.5 w-3.5 ${refreshing ? 'animate-spin' : ''}`} />
                Refresh
              </button>
              <button
                type="button"
                onClick={handleLogout}
                className="inline-flex items-center gap-1.5 rounded-full border border-rose-500/35 bg-rose-500/15 px-4 py-2 text-xs font-semibold text-rose-200 transition hover:bg-rose-500/25 hover:text-white"
              >
                <LogOut className="h-3.5 w-3.5" />
                Log Out
              </button>
            </div>
          </div>
        </div>

        {/* Account details grid */}
        <div className="grid grid-cols-1 gap-4 p-6 sm:grid-cols-2 sm:p-8">
          <div className="rounded-2xl border border-white/[0.07] bg-[#080a11] p-4">
            <div className="flex items-center gap-2 text-xs uppercase tracking-wider text-zinc-500">
              <Mail className="h-4 w-4 text-amber-400" />
              Email Address
            </div>
            <p className="mt-2 text-sm font-medium text-white">{user?.email}</p>
          </div>

          <div className="rounded-2xl border border-white/[0.07] bg-[#080a11] p-4">
            <div className="flex items-center gap-2 text-xs uppercase tracking-wider text-zinc-500">
              <CalendarDays className="h-4 w-4 text-amber-400" />
              Member Since
            </div>
            <p className="mt-2 text-sm font-medium text-white">
              {formatDate(user?.created_at)}
            </p>
          </div>

          <div className="rounded-2xl border border-white/[0.07] bg-[#080a11] p-4">
            <div className="flex items-center gap-2 text-xs uppercase tracking-wider text-zinc-500">
              <ShieldCheck className="h-4 w-4 text-emerald-400" />
              Authentication
            </div>
            <p className="mt-2 text-sm font-medium text-white">
              JWT Bearer Session Active
            </p>
            <p className="mt-0.5 text-xs text-zinc-400">
              Passwords protected with Argon2id hashing.
            </p>
          </div>

          <div className="rounded-2xl border border-white/[0.07] bg-[#080a11] p-4">
            <div className="flex items-center gap-2 text-xs uppercase tracking-wider text-zinc-500">
              <UserCheck className="h-4 w-4 text-emerald-400" />
              Account Status
            </div>
            <p className="mt-2 text-sm font-medium text-emerald-300">
              {user?.is_active ? 'Active & Verified' : 'Inactive'}
            </p>
            <p className="mt-0.5 text-xs text-zinc-400">
              User ID: #{user?.id}
            </p>
          </div>
        </div>

        {/* Footer actions */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-white/[0.07] bg-[#090c14] px-6 py-4 sm:px-8">
          <p className="text-xs text-zinc-400">
            This page is protected by FastAPI JWT verification (<code className="text-amber-300">GET /api/auth/me</code>).
          </p>
          <Link
            to="/"
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-amber-300 hover:text-amber-200"
          >
            <Film className="h-3.5 w-3.5" />
            Back to Movie Discovery
          </Link>
        </div>
      </div>
    </section>
  )
}

export default ProfilePage
