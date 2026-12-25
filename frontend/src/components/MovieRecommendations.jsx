import { useState } from 'react'
import {
  AlertCircle,
  Cpu,
  Database,
  Film,
  Loader2,
  RotateCcw,
  SlidersHorizontal,
  Sparkles,
} from 'lucide-react'
import { extractErrorMessage, fetchMovieRecommendations } from '../services/api'
import MovieCard from './MovieCard'

const MOODS = [
  { value: 'any', label: 'Any Mood' },
  { value: 'happy', label: 'Happy' },
  { value: 'sad', label: 'Sad' },
  { value: 'romantic', label: 'Romantic' },
  { value: 'adventurous', label: 'Adventurous' },
  { value: 'suspenseful', label: 'Suspenseful' },
  { value: 'relaxed', label: 'Relaxed' },
  { value: 'motivational', label: 'Motivational' },
  { value: 'emotional', label: 'Emotional' },
  { value: 'excited', label: 'Excited' },
  { value: 'thoughtful', label: 'Thoughtful' },
]

const GENRES = [
  { value: 'any', label: 'Any Genre' },
  { value: 'action', label: 'Action' },
  { value: 'comedy', label: 'Comedy' },
  { value: 'drama', label: 'Drama' },
  { value: 'horror', label: 'Horror' },
  { value: 'romance', label: 'Romance' },
  { value: 'thriller', label: 'Thriller' },
  { value: 'science fiction', label: 'Science Fiction' },
  { value: 'adventure', label: 'Adventure' },
]

const LANGUAGES = [
  { value: 'any', label: 'Any Language' },
  { value: 'English', label: 'English' },
  { value: 'Hindi', label: 'Hindi' },
  { value: 'Japanese', label: 'Japanese' },
  { value: 'Korean', label: 'Korean' },
  { value: 'Spanish', label: 'Spanish' },
  { value: 'French', label: 'French' },
  { value: 'Tamil', label: 'Tamil' },
  { value: 'Telugu', label: 'Telugu' },
]

function MovieRecommendations() {
  const [mood, setMood] = useState('adventurous')
  const [genre, setGenre] = useState('science fiction')
  const [language, setLanguage] = useState('English')
  const [limit, setLimit] = useState(5)

  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [result, setResult] = useState(null)

  const handleGenerate = async (event) => {
    if (event) event.preventDefault()
    if (loading) return

    setLoading(true)
    setError(null)
    try {
      const data = await fetchMovieRecommendations({
        mood,
        genre,
        language,
        limit,
      })
      setResult(data)
    } catch (err) {
      setError({
        status: err?.response?.status ?? null,
        message: extractErrorMessage(
          err,
          'Could not generate recommendations right now. Please try again.'
        ),
      })
    } finally {
      setLoading(false)
    }
  }

  const handleReset = () => {
    setMood('any')
    setGenre('any')
    setLanguage('any')
    setLimit(5)
    setError(null)
    setResult(null)
  }

  return (
    <div className="space-y-6">
      {/* Phase 3.3: Structured Smart Preference Recommendations */}
      <form
        onSubmit={handleGenerate}
        className="rounded-3xl border border-purple-500/20 bg-[#0d1019]/95 p-5 shadow-2xl shadow-purple-950/20 backdrop-blur-xl sm:p-7"
      >
        <div className="flex flex-col gap-3 border-b border-white/[0.07] pb-5 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-3">
            <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-purple-500 to-fuchsia-600 p-[1px]">
              <span className="flex h-full w-full items-center justify-center rounded-[11px] bg-[#0e101c]">
                <SlidersHorizontal className="h-4 w-4 text-purple-300" />
              </span>
            </span>
            <div>
              <h2 className="font-display text-lg font-semibold text-white">
                Smart Preference Recommendations
              </h2>
              <p className="text-xs text-zinc-400">
                Grounded exclusively in real movies stored in your MySQL database (`cinehub_ai_db`).
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={handleReset}
            disabled={loading}
            className="inline-flex w-fit items-center gap-1.5 rounded-full border border-white/10 bg-white/[0.04] px-3.5 py-1.5 text-xs font-medium text-zinc-300 transition hover:border-purple-400/40 hover:text-white disabled:opacity-50"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            Reset
          </button>
        </div>

        {/* Mood chips */}
        <div className="mt-5">
          <label className="mb-2.5 block text-xs font-semibold uppercase tracking-[0.16em] text-zinc-400">
            Mood
          </label>
          <div className="flex flex-wrap gap-2">
            {MOODS.map((item) => {
              const active = mood === item.value
              return (
                <button
                  key={item.value}
                  type="button"
                  onClick={() => setMood(item.value)}
                  disabled={loading}
                  className={`rounded-full px-3.5 py-1.5 text-xs font-medium transition ${
                    active
                      ? 'bg-gradient-to-r from-purple-500 to-violet-600 text-white shadow-md shadow-purple-700/30'
                      : 'border border-white/10 bg-[#141724] text-zinc-300 hover:border-purple-400/45 hover:text-white'
                  } disabled:opacity-60`}
                >
                  {item.label}
                </button>
              )
            })}
          </div>
        </div>

        {/* Dropdown controls */}
        <div className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div>
            <label
              htmlFor="rec-genre"
              className="mb-1.5 block text-xs font-semibold uppercase tracking-[0.16em] text-zinc-400"
            >
              Genre
            </label>
            <select
              id="rec-genre"
              value={genre}
              onChange={(event) => setGenre(event.target.value)}
              disabled={loading}
              className="w-full rounded-xl border border-white/10 bg-[#080a11] px-3.5 py-2.5 text-sm text-white transition focus:border-purple-500/60 focus:outline-none focus:ring-2 focus:ring-purple-500/20"
            >
              {GENRES.map((item) => (
                <option key={item.value} value={item.value} className="bg-[#0e111b]">
                  {item.label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label
              htmlFor="rec-language"
              className="mb-1.5 block text-xs font-semibold uppercase tracking-[0.16em] text-zinc-400"
            >
              Language
            </label>
            <select
              id="rec-language"
              value={language}
              onChange={(event) => setLanguage(event.target.value)}
              disabled={loading}
              className="w-full rounded-xl border border-white/10 bg-[#080a11] px-3.5 py-2.5 text-sm text-white transition focus:border-purple-500/60 focus:outline-none focus:ring-2 focus:ring-purple-500/20"
            >
              {LANGUAGES.map((item) => (
                <option key={item.value} value={item.value} className="bg-[#0e111b]">
                  {item.label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label
              htmlFor="rec-limit"
              className="mb-1.5 block text-xs font-semibold uppercase tracking-[0.16em] text-zinc-400"
            >
              Number of Recommendations ({limit})
            </label>
            <input
              id="rec-limit"
              type="range"
              min={1}
              max={10}
              value={limit}
              onChange={(event) => setLimit(Number(event.target.value))}
              disabled={loading}
              className="mt-2.5 h-2 w-full cursor-pointer appearance-none rounded-lg bg-white/10 accent-purple-500"
            />
          </div>
        </div>

        <div className="mt-6 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <p className="inline-flex items-center gap-1.5 text-xs text-zinc-400">
            <Database className="h-3.5 w-3.5 text-purple-400" />
            Every movie ID returned by Groq is verified against MySQL before display.
          </p>

          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center justify-center gap-2 rounded-2xl bg-gradient-to-r from-purple-500 to-fuchsia-600 px-6 py-3 text-sm font-semibold text-white shadow-lg shadow-purple-700/30 transition hover:brightness-110 active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-60"
          >
            {loading ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                Generating Recommendations…
              </>
            ) : (
              <>
                <Sparkles className="h-4 w-4" />
                Generate Recommendations
              </>
            )}
          </button>
        </div>
      </form>

      {/* Error feedback */}
      {error && (
        <div
          role="alert"
          className="flex flex-col gap-3 rounded-2xl border border-rose-500/35 bg-rose-500/10 p-4 text-sm text-rose-200 sm:flex-row sm:items-center sm:justify-between"
        >
          <div className="flex items-start gap-2.5">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-400" />
            <div>
              <p>{error.message}</p>
              {error.status && (
                <p className="mt-0.5 text-xs text-rose-300/80">HTTP {error.status}</p>
              )}
            </div>
          </div>
          <button
            type="button"
            onClick={() => handleGenerate()}
            disabled={loading}
            className="inline-flex w-fit items-center gap-1.5 rounded-full border border-rose-400/40 bg-rose-500/15 px-3.5 py-1.5 text-xs font-medium text-rose-100 hover:bg-rose-500/25"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            Retry
          </button>
        </div>
      )}

      {/* Results area */}
      {result && (
        <div className="space-y-5">
          {/* Status bar */}
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-white/[0.08] bg-[#0e111b]/90 px-4 py-3 text-xs text-zinc-300">
            <div className="flex items-center gap-2">
              <Film className="h-4 w-4 text-purple-400" />
              <span>{result.message}</span>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              {result.model && (
                <span className="inline-flex items-center gap-1 rounded-md border border-purple-500/25 bg-purple-500/10 px-2 py-0.5 text-[11px] text-purple-300">
                  <Cpu className="h-3 w-3" />
                  {result.model}
                </span>
              )}
              {result.usage?.total_tokens != null && (
                <span className="rounded-md bg-white/[0.05] px-2 py-0.5 text-[11px] text-zinc-400">
                  {result.usage.total_tokens} tokens
                </span>
              )}
            </div>
          </div>

          {/* Grounded movie cards */}
          {result.recommendations?.length > 0 ? (
            <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
              {result.recommendations.map((movie) => (
                <MovieCard
                  key={movie.id}
                  movie={movie}
                  aiReason={movie.reason}
                  aiReasonTitle="Why this movie matches your mood"
                  accentVariant="purple"
                />
              ))}
            </div>
          ) : (
            <div className="flex flex-col items-center justify-center rounded-3xl border border-dashed border-purple-500/25 bg-[#0e111b]/70 px-6 py-14 text-center">
              <Database className="h-10 w-10 text-purple-400/70" />
              <h3 className="mt-4 font-display text-lg font-semibold text-white">
                {result.source === 'database_empty'
                  ? 'No Movies in Database Yet'
                  : 'No Matching Movies Found'}
              </h3>
              <p className="mt-2 max-w-lg text-sm leading-relaxed text-zinc-400">
                {result.message}
              </p>
            </div>
          )}
        </div>
      )}
    </div>
  )
}

export default MovieRecommendations
