import { useCallback, useEffect, useState } from 'react'
import {
  Activity, AlertTriangle, BarChart3, CheckCircle2, Film, MailCheck, RefreshCw,
  Search, ShieldCheck, Star, Ticket, Users,
} from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import {
  fetchAdminCatalog, fetchAdminOverview, setAdminMovieAvailability,
} from '../services/api'

const PAGE_SIZE = 20

function formatDate(value) {
  if (!value) return '—'
  return new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(value))
}

function StatCard({ label, value, detail, icon: Icon, accent }) {
  return (
    <article className="rounded-2xl border border-white/[0.08] bg-[#10121b] p-5">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-sm text-zinc-400">{label}</p>
          <p className="mt-2 text-3xl font-bold tracking-tight text-white">{value ?? '—'}</p>
          <p className="mt-1 text-xs text-zinc-500">{detail}</p>
        </div>
        <span className={`flex h-11 w-11 items-center justify-center rounded-xl border ${accent}`}>
          <Icon className="h-5 w-5" />
        </span>
      </div>
    </article>
  )
}

function AdminPage() {
  const { user } = useAuth()
  const [overview, setOverview] = useState(null)
  const [movies, setMovies] = useState([])
  const [movieTotal, setMovieTotal] = useState(0)
  const [query, setQuery] = useState('')
  const [activeQuery, setActiveQuery] = useState('')
  const [offset, setOffset] = useState(0)
  const [catalogRefresh, setCatalogRefresh] = useState(0)
  const [loading, setLoading] = useState(true)
  const [catalogLoading, setCatalogLoading] = useState(true)
  const [updatingId, setUpdatingId] = useState(null)
  const [error, setError] = useState('')

  const loadOverview = useCallback(async () => {
    try {
      const data = await fetchAdminOverview()
      setOverview(data)
      setError('')
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not load the admin overview.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    let cancelled = false
    fetchAdminOverview()
      .then((data) => {
        if (cancelled) return
        setOverview(data)
        setError('')
      })
      .catch((err) => {
        if (!cancelled) setError(err?.response?.data?.detail || 'Could not load the admin overview.')
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => { cancelled = true }
  }, [])

  useEffect(() => {
    let cancelled = false
    fetchAdminCatalog({ q: activeQuery, offset, limit: PAGE_SIZE })
      .then((data) => {
        if (cancelled) return
        setMovies(data.items || [])
        setMovieTotal(data.total || 0)
      })
      .catch((err) => {
        if (!cancelled) setError(err?.response?.data?.detail || 'Could not load the movie catalog.')
      })
      .finally(() => {
        if (!cancelled) setCatalogLoading(false)
      })
    return () => { cancelled = true }
  }, [activeQuery, offset, catalogRefresh])

  const searchMovies = (event) => {
    event.preventDefault()
    setCatalogLoading(true)
    setOffset(0)
    setActiveQuery(query.trim())
    setCatalogRefresh((value) => value + 1)
  }

  const toggleAvailability = async (movie) => {
    setUpdatingId(movie.id)
    try {
      const updated = await setAdminMovieAvailability(movie.id, !movie.is_available)
      setMovies((current) => current.map((item) => item.id === movie.id ? { ...item, is_available: updated.is_available } : item))
      await loadOverview()
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not update movie availability.')
    } finally {
      setUpdatingId(null)
    }
  }

  if (user && !user.is_admin) {
    return <main className="mx-auto max-w-3xl px-4 py-20"><div className="rounded-3xl border border-rose-400/20 bg-rose-400/[0.06] p-8 text-center"><ShieldCheck className="mx-auto h-10 w-10 text-rose-300" /><h1 className="mt-4 text-2xl font-bold">Administrator access required</h1><p className="mt-2 text-zinc-400">This account is not on the server’s ADMIN_EMAILS allowlist.</p></div></main>
  }

  const metrics = overview?.metrics || {}
  const emailDelivery = overview?.email_delivery
  const maxSignups = Math.max(1, ...(overview?.signup_trend || []).map((item) => item.count))

  return (
    <main className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
      <header className="mb-8 flex flex-col gap-5 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <div className="mb-3 inline-flex items-center gap-2 rounded-full border border-amber-300/20 bg-amber-300/[0.07] px-3 py-1 text-xs font-semibold uppercase tracking-[0.16em] text-amber-200"><ShieldCheck className="h-3.5 w-3.5" /> Admin workspace</div>
          <h1 className="text-3xl font-bold tracking-tight text-white sm:text-4xl">Operations overview</h1>
          <p className="mt-2 text-zinc-400">User activity, platform health signals, and movie catalog controls.</p>
        </div>
        <button type="button" onClick={() => { setLoading(true); setCatalogLoading(true); loadOverview(); setCatalogRefresh((value) => value + 1) }} className="inline-flex items-center justify-center gap-2 rounded-xl border border-white/10 bg-white/[0.05] px-4 py-2.5 text-sm font-semibold text-zinc-200 transition hover:bg-white/10"><RefreshCw className="h-4 w-4" /> Refresh dashboard</button>
      </header>

      {error && <div role="alert" className="mb-6 flex items-start gap-3 rounded-xl border border-rose-400/25 bg-rose-400/[0.07] p-4 text-sm text-rose-200"><AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />{error}</div>}

      <section aria-label="Platform metrics" className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-6">
        <StatCard label="Registered users" value={loading ? '…' : metrics.total_users} detail={`${metrics.new_users_7d ?? 0} joined in the last 7 days`} icon={Users} accent="border-sky-400/20 bg-sky-400/[0.08] text-sky-300" />
        <StatCard label="Verified accounts" value={loading ? '…' : metrics.verified_users} detail={`${metrics.active_users ?? 0} active accounts`} icon={CheckCircle2} accent="border-emerald-400/20 bg-emerald-400/[0.08] text-emerald-300" />
        <StatCard label="Bookings" value={loading ? '…' : metrics.total_bookings} detail="All recorded bookings" icon={Ticket} accent="border-violet-400/20 bg-violet-400/[0.08] text-violet-300" />
        <StatCard label="Movie reviews" value={loading ? '…' : metrics.total_reviews} detail={`${metrics.available_movies ?? 0} of ${metrics.total_movies ?? 0} movies available`} icon={Star} accent="border-amber-300/20 bg-amber-300/[0.08] text-amber-200" />
        <StatCard label="Service errors" value={loading ? '…' : metrics.total_errors_24h} detail="Recorded in the last 24 hours" icon={AlertTriangle} accent="border-rose-400/20 bg-rose-400/[0.08] text-rose-300" />
        <StatCard label="OTP email" value={loading ? '…' : emailDelivery?.configured ? 'Configured' : 'Needs setup'} detail={loading ? 'Checking configuration' : emailDelivery?.provider || 'Provider status unavailable'} icon={MailCheck} accent={emailDelivery?.configured ? 'border-emerald-400/20 bg-emerald-400/[0.08] text-emerald-300' : 'border-amber-300/20 bg-amber-300/[0.08] text-amber-200'} />
      </section>

      <section className="mt-6 grid gap-6 xl:grid-cols-[1.2fr_0.8fr]">
        <article className="rounded-2xl border border-white/[0.08] bg-[#10121b] p-5 sm:p-6">
          <div className="flex items-center gap-3"><span className="flex h-10 w-10 items-center justify-center rounded-xl bg-violet-400/10 text-violet-300"><BarChart3 className="h-5 w-5" /></span><div><h2 className="font-semibold text-white">New accounts</h2><p className="text-sm text-zinc-500">Daily signups over the last 7 days</p></div></div>
          <div className="mt-7 flex h-40 items-end gap-2 sm:gap-4" role="img" aria-label="Daily account signups for the last seven days">
            {(overview?.signup_trend || []).map((day) => <div key={day.date} className="flex h-full min-w-0 flex-1 flex-col items-center justify-end gap-2"><span className="text-xs text-zinc-400">{day.count}</span><div className="w-full max-w-10 rounded-t-md bg-gradient-to-t from-violet-700 to-fuchsia-400" style={{ height: `${Math.max(6, (day.count / maxSignups) * 100)}%` }} /><span className="text-[10px] text-zinc-500 sm:text-xs">{new Intl.DateTimeFormat(undefined, { weekday: 'short' }).format(new Date(`${day.date}T12:00:00`))}</span></div>)}
          </div>
        </article>

        <article className="rounded-2xl border border-white/[0.08] bg-[#10121b] p-5 sm:p-6">
          <div className="flex items-center gap-3"><span className="flex h-10 w-10 items-center justify-center rounded-xl bg-amber-300/10 text-amber-200"><Film className="h-5 w-5" /></span><div><h2 className="font-semibold text-white">Catalog by language</h2><p className="text-sm text-zinc-500">Movie records in the database</p></div></div>
          <div className="mt-5 space-y-3">{(overview?.languages || []).map((item) => <div key={item.language}><div className="mb-1 flex justify-between text-sm"><span className="text-zinc-300">{item.language}</span><span className="text-zinc-500">{item.count}</span></div><div className="h-1.5 overflow-hidden rounded-full bg-white/[0.07]"><div className="h-full rounded-full bg-gradient-to-r from-amber-300 to-rose-400" style={{ width: `${Math.max(4, (item.count / Math.max(1, metrics.total_movies)) * 100)}%` }} /></div></div>)}{!overview?.languages?.length && <p className="py-8 text-center text-sm text-zinc-500">No language data available.</p>}</div>
        </article>
      </section>

      <section className="mt-6 grid gap-6 xl:grid-cols-2">
        <article className="overflow-hidden rounded-2xl border border-white/[0.08] bg-[#10121b]">
          <div className="flex items-center gap-3 border-b border-white/[0.07] px-5 py-4"><Activity className="h-5 w-5 text-emerald-300" /><div><h2 className="font-semibold text-white">Recent activity</h2><p className="text-xs text-zinc-500">Signups, bookings, and reviews</p></div></div>
          <div className="divide-y divide-white/[0.06]">{(overview?.recent_activity || []).map((item) => <div key={item.id} className="flex items-start gap-3 px-5 py-3.5"><span className={`mt-1 h-2 w-2 shrink-0 rounded-full ${item.type === 'booking' ? 'bg-violet-300' : item.type === 'review' ? 'bg-amber-300' : 'bg-emerald-300'}`} /><div className="min-w-0 flex-1"><p className="text-sm text-zinc-200">{item.description} <span className="text-zinc-500">· {item.user_name}</span></p><p className="truncate text-xs text-zinc-500">{item.user_email}</p></div><time className="shrink-0 text-[11px] text-zinc-500">{formatDate(item.created_at)}</time></div>)}{!overview?.recent_activity?.length && <p className="p-6 text-center text-sm text-zinc-500">No recent activity.</p>}</div>
        </article>
        <article className="overflow-hidden rounded-2xl border border-white/[0.08] bg-[#10121b]">
          <div className="border-b border-white/[0.07] px-5 py-4"><h2 className="font-semibold text-white">Latest registered users</h2><p className="text-xs text-zinc-500">Most recent account records</p></div>
          <div className="divide-y divide-white/[0.06]">{(overview?.recent_users || []).map((item) => <div key={item.id} className="flex items-center justify-between gap-3 px-5 py-3"><div className="min-w-0"><p className="truncate text-sm font-medium text-zinc-200">{item.name}</p><p className="truncate text-xs text-zinc-500">{item.email}</p></div><div className="text-right"><span className={`rounded-full px-2 py-1 text-[10px] font-semibold ${item.is_verified ? 'bg-emerald-400/10 text-emerald-300' : 'bg-amber-300/10 text-amber-200'}`}>{item.is_verified ? 'Verified' : 'Pending'}</span><p className="mt-1 text-[10px] text-zinc-600">{formatDate(item.created_at)}</p></div></div>)}{!overview?.recent_users?.length && <p className="p-6 text-center text-sm text-zinc-500">No user records.</p>}</div>
        </article>
      </section>

      <section className="mt-6 overflow-hidden rounded-2xl border border-white/[0.08] bg-[#10121b]">
        <div className="flex items-center gap-3 border-b border-white/[0.07] px-5 py-4"><AlertTriangle className="h-5 w-5 text-rose-300" /><div><h2 className="font-semibold text-white">Recent server errors</h2><p className="text-xs text-zinc-500">Recorded 5xx/configuration errors · request data is not stored</p></div></div>
        <div className="divide-y divide-white/[0.06]">{(overview?.recent_errors || []).slice(0, 8).map((item) => <div key={item.id} className="flex flex-wrap items-center gap-x-4 gap-y-1 px-5 py-3 text-sm"><span className="rounded-md bg-rose-400/10 px-2 py-1 text-xs font-semibold text-rose-300">{item.status_code}</span><span className="font-mono text-xs text-zinc-300">{item.error_type}</span><span className="font-mono text-xs text-zinc-500">{item.method} {item.path}</span><time className="ml-auto text-xs text-zinc-600">{formatDate(item.created_at)}</time></div>)}{!overview?.recent_errors?.length && <p className="p-6 text-center text-sm text-emerald-300">No recorded server errors. The service error log is clear.</p>}</div>
      </section>

      <section className="mt-6 overflow-hidden rounded-2xl border border-white/[0.08] bg-[#10121b]">
        <div className="flex flex-col gap-4 border-b border-white/[0.07] p-5 sm:flex-row sm:items-center sm:justify-between"><div><h2 className="font-semibold text-white">Movie catalog controls</h2><p className="text-sm text-zinc-500">Search the catalog and control whether each movie is visible.</p></div><form onSubmit={searchMovies} className="flex gap-2"><label className="relative"><span className="sr-only">Search movies</span><Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-zinc-500" /><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Title, genre, language" className="w-full rounded-xl border border-white/10 bg-black/20 py-2.5 pl-9 pr-3 text-sm text-white outline-none placeholder:text-zinc-600 focus:border-violet-400/50 sm:w-64" /></label><button className="rounded-xl bg-violet-500 px-4 text-sm font-semibold text-white transition hover:bg-violet-400">Search</button></form></div>
        <div className="overflow-x-auto">{catalogLoading ? <p className="p-8 text-center text-sm text-zinc-500">Loading movie catalog…</p> : <table className="w-full min-w-[680px] text-left text-sm"><thead className="bg-white/[0.025] text-xs uppercase tracking-wide text-zinc-500"><tr><th className="px-5 py-3 font-medium">Movie</th><th className="px-4 py-3 font-medium">Language</th><th className="px-4 py-3 font-medium">Genre</th><th className="px-4 py-3 font-medium">Rating</th><th className="px-5 py-3 text-right font-medium">Availability</th></tr></thead><tbody className="divide-y divide-white/[0.06]">{movies.map((movie) => <tr key={movie.id} className="hover:bg-white/[0.025]"><td className="px-5 py-3"><p className="font-medium text-zinc-200">{movie.title}</p><p className="text-xs text-zinc-600">{movie.release_year || 'Year unknown'}</p></td><td className="px-4 py-3 text-zinc-400">{movie.language || '—'}</td><td className="px-4 py-3 text-zinc-400">{movie.genre || '—'}</td><td className="px-4 py-3 text-amber-200">{movie.rating ? `★ ${movie.rating}` : '—'}</td><td className="px-5 py-3 text-right"><button type="button" disabled={updatingId === movie.id} onClick={() => toggleAvailability(movie)} aria-label={`${movie.is_available ? 'Hide' : 'Show'} ${movie.title}`} className={`rounded-full px-3 py-1.5 text-xs font-semibold transition disabled:opacity-50 ${movie.is_available ? 'bg-emerald-400/10 text-emerald-300 hover:bg-rose-400/10 hover:text-rose-200' : 'bg-zinc-700/60 text-zinc-300 hover:bg-emerald-400/10 hover:text-emerald-200'}`}>{updatingId === movie.id ? 'Saving…' : movie.is_available ? 'Visible' : 'Hidden'}</button></td></tr>)}</tbody></table>}{!catalogLoading && movies.length === 0 && <p className="p-8 text-center text-sm text-zinc-500">No movies match this search.</p>}</div>
        <div className="flex items-center justify-between border-t border-white/[0.07] px-5 py-3 text-xs text-zinc-500"><span>{movieTotal} movie records</span><div className="flex gap-2"><button type="button" disabled={offset === 0 || catalogLoading} onClick={() => { setCatalogLoading(true); setOffset((value) => Math.max(0, value - PAGE_SIZE)) }} className="rounded-lg border border-white/10 px-3 py-1.5 disabled:opacity-40">Previous</button><button type="button" disabled={offset + PAGE_SIZE >= movieTotal || catalogLoading} onClick={() => { setCatalogLoading(true); setOffset((value) => value + PAGE_SIZE) }} className="rounded-lg border border-white/10 px-3 py-1.5 disabled:opacity-40">Next</button></div></div>
      </section>
      <p className="mt-4 text-right text-xs text-zinc-600">Data refreshed from the application database · {overview?.generated_at ? formatDate(overview.generated_at) : '—'}</p>
    </main>
  )
}

export default AdminPage
