import { useCallback, useEffect, useState } from 'react'
import { LoaderCircle, MessageSquareText, Send, Sparkles, ThumbsDown, ThumbsUp, Minus } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { extractErrorMessage, fetchAvailableMovies, fetchMovieReviews, submitMovieReview } from '../services/api'

const SENTIMENT = {
  positive: { label: 'Positive', icon: ThumbsUp, style: 'border-emerald-400/20 bg-emerald-400/10 text-emerald-300' },
  negative: { label: 'Negative', icon: ThumbsDown, style: 'border-rose-400/20 bg-rose-400/10 text-rose-300' },
  neutral: { label: 'Neutral', icon: Minus, style: 'border-zinc-400/20 bg-zinc-400/10 text-zinc-300' },
}

function ReviewsPage() {
  const { isAuthenticated } = useAuth()
  const [movies, setMovies] = useState([])
  const [movieId, setMovieId] = useState('')
  const [data, setData] = useState(null)
  const [text, setText] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  useEffect(() => {
    let cancelled = false
    queueMicrotask(() => {
      if (cancelled) return
      fetchAvailableMovies().then((rows) => { if (!cancelled) setMovies(rows) })
        .catch((err) => { if (!cancelled) setError(extractErrorMessage(err, 'Could not load movies.')) })
    })
    return () => { cancelled = true }
  }, [])

  const loadReviews = useCallback(async (id) => {
    if (!id) { setData(null); return }
    setBusy(true); setError('')
    try { setData(await fetchMovieReviews(id)) }
    catch (err) { setError(extractErrorMessage(err, 'Could not load reviews.')) }
    finally { setBusy(false) }
  }, [])

  useEffect(() => {
    let cancelled = false
    queueMicrotask(() => { if (!cancelled) void loadReviews(movieId) })
    return () => { cancelled = true }
  }, [loadReviews, movieId])

  async function submit(event) {
    event.preventDefault()
    if (!movieId || text.trim().length < 5) return
    setBusy(true); setError(''); setNotice('')
    try {
      const result = await submitMovieReview(movieId, text.trim())
      setText('')
      setNotice(`Your review was analyzed as ${result.review.sentiment}.`)
      await loadReviews(movieId)
    } catch (err) { setError(extractErrorMessage(err, 'Could not analyze and save your review.')) }
    finally { setBusy(false) }
  }

  return <section className="mx-auto max-w-5xl px-4 py-10 sm:px-6">
    <div className="max-w-3xl"><p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[.22em] text-amber-400"><Sparkles className="h-4 w-4"/> Phase 5 · AI Review Analyzer</p><h1 className="mt-3 font-display text-3xl font-bold text-white sm:text-4xl">Movie reviews, understood</h1><p className="mt-3 text-sm leading-6 text-zinc-400">Share your thoughts on a movie. CineHub AI labels the review’s sentiment and summarizes audience reactions.</p></div>
    <label className="mt-7 block max-w-lg text-xs font-medium text-zinc-400">Choose a movie<select value={movieId} onChange={(event) => setMovieId(event.target.value)} className="mt-2 block w-full rounded-xl border border-white/10 bg-[#11131c] px-3 py-3 text-sm text-white"><option value="">Select from the movie catalog</option>{movies.map((movie) => <option key={movie.id} value={movie.id}>{movie.title}</option>)}</select></label>
    {error && <div role="alert" className="mt-5 rounded-xl border border-rose-400/25 bg-rose-400/10 p-4 text-sm text-rose-200">{error}</div>}
    {notice && <div role="status" className="mt-5 rounded-xl border border-emerald-400/25 bg-emerald-400/10 p-4 text-sm text-emerald-200">{notice}</div>}
    {movieId && <>
      {isAuthenticated ? <form onSubmit={submit} className="mt-6 rounded-2xl border border-white/[.08] bg-[#0e111a] p-5"><label htmlFor="movie-review" className="text-sm font-semibold text-white">Write your review</label><textarea id="movie-review" value={text} onChange={(event) => setText(event.target.value)} minLength={5} maxLength={2000} rows={4} placeholder="What worked for you? What would you tell another movie fan?" className="mt-3 w-full resize-y rounded-xl border border-white/10 bg-black/20 p-3 text-sm leading-6 text-zinc-100 outline-none placeholder:text-zinc-600 focus:border-amber-300/50"/><div className="mt-3 flex flex-wrap items-center justify-between gap-3"><p className="max-w-xl text-xs leading-5 text-zinc-500">Your review text is sent to Groq AI for sentiment analysis. It is stored with your account and shown publicly with your display name.</p><button disabled={busy || text.trim().length < 5} className="inline-flex items-center gap-2 rounded-xl bg-amber-300 px-4 py-2.5 text-sm font-semibold text-zinc-950 disabled:opacity-40"><Send className="h-4 w-4"/>{busy ? 'Analyzing…' : 'Analyze & post'}</button></div></form> : <div className="mt-6 rounded-xl border border-white/10 bg-[#0e111a] p-4 text-sm text-zinc-400"><Link to="/login" className="font-semibold text-amber-300 hover:text-amber-200">Log in</Link> to submit a review. Existing reviews are visible below.</div>}
      {busy && !data && <p className="mt-6 text-sm text-zinc-400"><LoaderCircle className="mr-2 inline h-4 w-4 animate-spin"/>Loading review analysis…</p>}
      {data && <>
        <div className="mt-7 grid gap-3 sm:grid-cols-4">{[['All reviews', data.total_reviews], ...Object.entries(data.sentiment_counts).map(([label, count]) => [label, count])].map(([label, count]) => <div key={label} className="rounded-xl border border-white/[.08] bg-[#0e111a] p-4"><p className="text-xs capitalize text-zinc-500">{label}</p><p className="mt-1 text-2xl font-bold text-white">{count}</p></div>)}</div>
        {data.audience_summary && <div className="mt-4 rounded-2xl border border-amber-300/15 bg-amber-300/[.05] p-5"><h2 className="flex items-center gap-2 text-sm font-semibold text-amber-200"><Sparkles className="h-4 w-4"/>Audience summary</h2><p className="mt-2 text-sm leading-6 text-zinc-300">{data.audience_summary}</p></div>}
        <div className="mt-8"><h2 className="flex items-center gap-2 text-xl font-semibold text-white"><MessageSquareText className="h-5 w-5 text-amber-300"/>Reviews for {data.movie_title}</h2>{data.reviews.length === 0 ? <p className="mt-4 text-sm text-zinc-500">No reviews yet. Be the first to share your thoughts.</p> : <div className="mt-4 space-y-3">{data.reviews.map((review) => { const tag = SENTIMENT[review.sentiment] || SENTIMENT.neutral; const Icon = tag.icon; return <article key={review.id} className="rounded-2xl border border-white/[.08] bg-[#0e111a] p-5"><div className="flex flex-wrap items-center justify-between gap-3"><p className="text-sm font-semibold text-white">{review.user_name}</p><span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs ${tag.style}`}><Icon className="h-3.5 w-3.5"/>{tag.label}</span></div><p className="mt-3 whitespace-pre-wrap text-sm leading-6 text-zinc-300">{review.review_text}</p><p className="mt-3 border-l-2 border-amber-300/30 pl-3 text-xs leading-5 text-zinc-500">AI: {review.sentiment_summary}</p></article> })}</div>}</div>
      </>}
    </>}
  </section>
}

export default ReviewsPage
