import { useState } from 'react'
import {
  AlertCircle,
  Brain,
  Cpu,
  Database,
  Film,
  Loader2,
  RotateCcw,
  Sparkles,
} from 'lucide-react'
import {
  detectMoodFromText,
  extractErrorMessage,
  fetchMovieRecommendations,
} from '../services/api'
import MovieCard from './MovieCard'

const EXAMPLE_PROMPTS = [
  'I am feeling happy today.',
  'I am sad and want something inspiring.',
  'I want an exciting movie full of action.',
  'I want to relax after a stressful day.',
  'I want something romantic.',
  'I am bored and need entertainment.',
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

const CONFIDENCE_STYLES = {
  high: 'border-emerald-500/30 bg-emerald-500/15 text-emerald-300',
  medium: 'border-purple-500/30 bg-purple-500/15 text-purple-200',
  low: 'border-amber-500/30 bg-amber-500/15 text-amber-200',
}

function titleCase(value) {
  if (!value) return ''
  return value
    .split(/\s+/)
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(' ')
}

function MoodRecommendations() {
  const [moodText, setMoodText] = useState('')
  const [language, setLanguage] = useState('any')
  const [limit, setLimit] = useState(5)

  const [detecting, setDetecting] = useState(false)
  const [generating, setGenerating] = useState(false)
  const [detected, setDetected] = useState(null)
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)

  const isBusy = detecting || generating

  const handleDetectMood = async (event) => {
    if (event) event.preventDefault()
    if (isBusy) return

    const trimmed = moodText.trim()
    if (trimmed.length < 3) {
      setError({
        status: null,
        message: 'Please describe how you are feeling in at least 3 characters.',
      })
      return
    }

    setDetecting(true)
    setError(null)
    setResult(null)
    try {
      const data = await detectMoodFromText({ moodText: trimmed })
      setDetected(data)
    } catch (err) {
      setError({
        status: err?.response?.status ?? null,
        message: extractErrorMessage(
          err,
          'Could not detect your mood right now. Please try again.'
        ),
      })
    } finally {
      setDetecting(false)
    }
  }

  const handleGenerateRecommendations = async () => {
    if (isBusy) return
    if (!detected?.detected_mood) {
      setError({
        status: null,
        message: 'Click "Detect My Mood" first so we can match movies to your feeling.',
      })
      return
    }

    setGenerating(true)
    setError(null)
    try {
      const data = await fetchMovieRecommendations({
        mood: detected.detected_mood,
        moodText: moodText.trim(),
        genre: null,
        language,
        limit,
      })
      setResult(data)
    } catch (err) {
      setError({
        status: err?.response?.status ?? null,
        message: extractErrorMessage(
          err,
          'Could not generate mood-based recommendations right now.'
        ),
      })
    } finally {
      setGenerating(false)
    }
  }

  const handleReset = () => {
    setMoodText('')
    setLanguage('any')
    setLimit(5)
    setDetected(null)
    setResult(null)
    setError(null)
  }

  return (
    <section
      aria-label="Mood-based AI movie recommendations"
      className="space-y-5"
    >
      <div className="rounded-3xl border border-purple-500/25 bg-[#0d1019]/95 p-5 shadow-2xl shadow-purple-950/25 backdrop-blur-xl sm:p-7">
        {/* Section Header */}
        <div className="flex flex-col gap-3 border-b border-white/[0.07] pb-5 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-3">
            <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-fuchsia-500 to-purple-600 p-[1px]">
              <span className="flex h-full w-full items-center justify-center rounded-[11px] bg-[#0e101c]">
                <Brain className="h-4 w-4 text-purple-300" />
              </span>
            </span>
            <div>
              <h2 className="font-display text-lg font-semibold text-white">
                Mood-Based Recommendations
              </h2>
              <p className="text-xs text-zinc-400">
                Describe how you feel in your own words — Groq AI detects your mood and matches real movies from MySQL.
              </p>
            </div>
          </div>

          {(moodText || detected || result || error) && (
            <button
              type="button"
              onClick={handleReset}
              disabled={isBusy}
              className="inline-flex w-fit items-center gap-1.5 rounded-full border border-white/10 bg-white/[0.04] px-3.5 py-1.5 text-xs font-medium text-zinc-300 transition hover:border-purple-400/40 hover:text-white disabled:opacity-50"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              Reset Mood
            </button>
          )}
        </div>

        {/* Natural language mood input */}
        <form onSubmit={handleDetectMood} className="mt-5 space-y-4">
          <div>
            <div className="mb-1.5 flex items-center justify-between text-xs">
              <label
                htmlFor="mood-text-input"
                className="font-semibold uppercase tracking-[0.16em] text-zinc-400"
              >
                How are you feeling right now?
              </label>
              <span className="text-[11px] text-zinc-500">
                {moodText.length}/500
              </span>
            </div>

            <textarea
              id="mood-text-input"
              rows={3}
              maxLength={500}
              value={moodText}
              onChange={(event) => {
                setMoodText(event.target.value)
                if (error && !error.status) setError(null)
              }}
              disabled={isBusy}
              placeholder="e.g., I am sad and want something inspiring, or I want to relax after a stressful day…"
              className="w-full resize-none rounded-2xl border border-white/10 bg-[#080a11] px-4 py-3 text-sm text-white placeholder-zinc-500 transition focus:border-purple-500/60 focus:outline-none focus:ring-2 focus:ring-purple-500/20 disabled:opacity-60"
            />
          </div>

          {/* Example prompt pills */}
          <div className="flex flex-wrap gap-2">
            {EXAMPLE_PROMPTS.map((sample) => (
              <button
                key={sample}
                type="button"
                disabled={isBusy}
                onClick={() => {
                  setMoodText(sample)
                  setError(null)
                }}
                className="rounded-full border border-white/10 bg-[#141724] px-3 py-1 text-[11px] text-zinc-300 transition hover:border-purple-400/45 hover:bg-purple-500/10 hover:text-purple-100 disabled:opacity-50"
              >
                {sample}
              </button>
            ))}
          </div>

          {/* Language + limit + Detect button */}
          <div className="grid grid-cols-1 gap-4 pt-1 sm:grid-cols-12 sm:items-end">
            <div className="sm:col-span-4">
              <label
                htmlFor="mood-language"
                className="mb-1.5 block text-xs font-semibold uppercase tracking-[0.16em] text-zinc-400"
              >
                Language
              </label>
              <select
                id="mood-language"
                value={language}
                onChange={(event) => setLanguage(event.target.value)}
                disabled={isBusy}
                className="w-full rounded-xl border border-white/10 bg-[#080a11] px-3.5 py-2.5 text-sm text-white focus:border-purple-500/60 focus:outline-none focus:ring-2 focus:ring-purple-500/20"
              >
                {LANGUAGES.map((item) => (
                  <option key={item.value} value={item.value} className="bg-[#0e111b]">
                    {item.label}
                  </option>
                ))}
              </select>
            </div>

            <div className="sm:col-span-4">
              <label
                htmlFor="mood-limit"
                className="mb-1.5 block text-xs font-semibold uppercase tracking-[0.16em] text-zinc-400"
              >
                Results ({limit})
              </label>
              <input
                id="mood-limit"
                type="range"
                min={1}
                max={10}
                value={limit}
                onChange={(event) => setLimit(Number(event.target.value))}
                disabled={isBusy}
                className="mb-2 h-2 w-full cursor-pointer appearance-none rounded-lg bg-white/10 accent-purple-500"
              />
            </div>

            <div className="sm:col-span-4">
              <button
                type="submit"
                disabled={isBusy}
                className="inline-flex w-full items-center justify-center gap-2 rounded-2xl border border-purple-400/40 bg-purple-500/20 px-5 py-2.5 text-sm font-semibold text-purple-100 transition hover:bg-purple-500/30 hover:text-white disabled:cursor-not-allowed disabled:opacity-60"
              >
                {detecting ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Detecting Mood…
                  </>
                ) : (
                  <>
                    <Brain className="h-4 w-4" />
                    Detect My Mood
                  </>
                )}
              </button>
            </div>
          </div>
        </form>

        {/* Detected mood card */}
        {detected && (
          <div className="mt-6 rounded-2xl border border-purple-500/30 bg-gradient-to-br from-purple-950/35 via-[#131626] to-[#0e101c] p-5">
            <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
              <div className="space-y-2">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-[11px] font-semibold uppercase tracking-[0.18em] text-purple-300">
                    Detected Mood
                  </span>
                  <span
                    className={`rounded-full border px-2.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider ${
                      CONFIDENCE_STYLES[detected.confidence] || CONFIDENCE_STYLES.medium
                    }`}
                  >
                    {detected.confidence} confidence
                  </span>
                  {detected.model && (
                    <span className="inline-flex items-center gap-1 rounded-md border border-white/10 bg-black/30 px-2 py-0.5 text-[10px] text-zinc-400">
                      <Cpu className="h-2.5 w-2.5" />
                      {detected.model}
                    </span>
                  )}
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <span className="rounded-full bg-gradient-to-r from-purple-500 to-fuchsia-600 px-4 py-1 font-display text-base font-bold text-white shadow-md shadow-purple-700/30">
                    {titleCase(detected.detected_mood)}
                  </span>
                  {detected.secondary_mood && (
                    <span className="rounded-full border border-purple-400/35 bg-purple-500/15 px-3 py-1 text-xs font-medium text-purple-200">
                      + {titleCase(detected.secondary_mood)}
                    </span>
                  )}
                </div>

                <p className="max-w-2xl text-xs leading-relaxed text-zinc-300">
                  {detected.summary}
                </p>

                {detected.suggested_genres?.length > 0 && (
                  <div className="flex flex-wrap items-center gap-1.5 pt-1 text-[11px]">
                    <span className="text-zinc-500">Suggested genres:</span>
                    {detected.suggested_genres.map((g) => (
                      <span
                        key={g}
                        className="rounded-md border border-white/10 bg-white/[0.05] px-2 py-0.5 text-zinc-200"
                      >
                        {titleCase(g)}
                      </span>
                    ))}
                  </div>
                )}
              </div>

              <button
                type="button"
                onClick={handleGenerateRecommendations}
                disabled={isBusy}
                className="inline-flex shrink-0 items-center justify-center gap-2 rounded-2xl bg-gradient-to-r from-purple-500 to-fuchsia-600 px-6 py-3 text-sm font-semibold text-white shadow-lg shadow-purple-700/30 transition hover:brightness-110 active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-60"
              >
                {generating ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Finding Movies…
                  </>
                ) : (
                  <>
                    <Sparkles className="h-4 w-4" />
                    Generate Recommendations
                  </>
                )}
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Error banner */}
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
        </div>
      )}

      {/* Results grid */}
      {result && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-white/[0.08] bg-[#0e111b]/90 px-4 py-3 text-xs text-zinc-300">
            <div className="flex items-center gap-2">
              <Film className="h-4 w-4 text-purple-400" />
              <span>{result.message}</span>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              {result.detected_mood && (
                <span className="rounded-md border border-purple-500/25 bg-purple-500/15 px-2 py-0.5 text-[11px] font-medium text-purple-200">
                  Mood: {titleCase(result.detected_mood)}
                </span>
              )}
              {result.model && (
                <span className="inline-flex items-center gap-1 rounded-md border border-purple-500/25 bg-purple-500/10 px-2 py-0.5 text-[11px] text-purple-300">
                  <Cpu className="h-3 w-3" />
                  {result.model}
                </span>
              )}
            </div>
          </div>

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
            <div className="flex flex-col items-center justify-center rounded-3xl border border-dashed border-purple-500/25 bg-[#0e111b]/70 px-6 py-12 text-center">
              <Database className="h-9 w-9 text-purple-400/70" />
              <h3 className="mt-3 font-display text-lg font-semibold text-white">
                {result.source === 'database_empty'
                  ? 'No Movies in Database Yet'
                  : 'No Matching Movies Found'}
              </h3>
              <p className="mt-1.5 max-w-lg text-sm leading-relaxed text-zinc-400">
                {result.message}
              </p>
            </div>
          )}
        </div>
      )}
    </section>
  )
}

export default MoodRecommendations
