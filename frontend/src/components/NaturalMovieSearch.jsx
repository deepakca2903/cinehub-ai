import { useState } from 'react'
import {
  AlertCircle,
  Cpu,
  Database,
  Film,
  History,
  Loader2,
  RotateCcw,
  Search,
  Sparkles,
  Trash2,
} from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { extractErrorMessage, runNaturalMovieSearch } from '../services/api'
import MovieCard from './MovieCard'

const MAX_RECENT_SEARCHES = 8

function readRecentSearches(storageKey) {
  try {
    const raw = localStorage.getItem(storageKey)
    if (!raw) return []
    const parsed = JSON.parse(raw)
    return Array.isArray(parsed) ? parsed.filter((s) => typeof s === 'string').slice(0, MAX_RECENT_SEARCHES) : []
  } catch {
    return []
  }
}

function saveRecentSearches(storageKey, items) {
  try {
    localStorage.setItem(storageKey, JSON.stringify(items))
  } catch {
    // Ignore storage quota errors
  }
}

const EXAMPLE_QUERIES = [
  'Show me movies like Christopher Nolan films.',
  'Recommend movies similar to David Fincher thrillers.',
  'Find Telugu action movies released after 2020.',
  'Find Telugu movies directed by Lokesh Kanagaraj.',
  'Find English crime dramas similar to Martin Scorsese movies.',
  'Show romantic movies with ratings above 8.',
  'Find Kannada thriller movies.',
  'Show comedy movies shorter than 120 minutes.',
]

const SORT_LABELS = {
  relevance: 'Relevance',
  rating_desc: 'Highest Rated',
  year_desc: 'Newest First',
  year_asc: 'Oldest First',
  duration_asc: 'Shortest First',
}

function buildFilterChips(filters) {
  if (!filters) return []
  const chips = []
  if (filters.title) chips.push({ label: 'Title', value: filters.title })
  if (filters.director) chips.push({ label: 'Director', value: filters.director })
  if (filters.similar_to_director) chips.push({ label: 'Similar Style', value: filters.similar_to_director })
  if (filters.language) chips.push({ label: 'Language', value: filters.language })
  if (filters.genre) chips.push({ label: 'Genre', value: filters.genre })
  if (filters.similar_to) chips.push({ label: 'Similar To', value: filters.similar_to })
  if (filters.min_rating != null) chips.push({ label: 'Min Rating', value: `${filters.min_rating}+` })
  if (filters.max_rating != null) chips.push({ label: 'Max Rating', value: `≤ ${filters.max_rating}` })
  if (filters.year_from != null && filters.year_to != null) {
    chips.push({ label: 'Years', value: `${filters.year_from}–${filters.year_to}` })
  } else if (filters.year_from != null) {
    chips.push({ label: 'Released From', value: String(filters.year_from) })
  } else if (filters.year_to != null) {
    chips.push({ label: 'Released Until', value: String(filters.year_to) })
  }
  if (filters.max_duration_minutes != null) {
    chips.push({ label: 'Max Runtime', value: `≤ ${filters.max_duration_minutes} min` })
  }
  if (filters.keywords?.length > 0) {
    chips.push({ label: 'Keywords', value: filters.keywords.join(', ') })
  }
  if (filters.sort_by && filters.sort_by !== 'relevance') {
    chips.push({ label: 'Sort', value: SORT_LABELS[filters.sort_by] || filters.sort_by })
  }
  return chips
}

function NaturalMovieSearch() {
  const { user } = useAuth()
  const storageKey = `cinehub_recent_searches_${user?.id ?? 'guest'}`

  const [query, setQuery] = useState('')
  const [limit, setLimit] = useState(10)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [response, setResponse] = useState(null)
  const [recentSearches, setRecentSearches] = useState(() => readRecentSearches(storageKey))

  const recordSearchHistory = (text) => {
    setRecentSearches((prev) => {
      const next = [
        text,
        ...prev.filter((item) => item.toLowerCase() !== text.toLowerCase()),
      ].slice(0, MAX_RECENT_SEARCHES)
      saveRecentSearches(storageKey, next)
      return next
    })
  }

  const clearSearchHistory = () => {
    setRecentSearches([])
    saveRecentSearches(storageKey, [])
  }

  const handleSearch = async (event, overrideQuery = null) => {
    if (event) event.preventDefault()
    if (loading) return

    const activeQuery = (overrideQuery ?? query).trim()
    if (activeQuery.length < 3) {
      setError({
        status: null,
        message: 'Please enter a search sentence of at least 3 characters.',
      })
      return
    }

    setLoading(true)
    setError(null)
    try {
      const data = await runNaturalMovieSearch({ query: activeQuery, limit })
      setResponse(data)
      recordSearchHistory(activeQuery)
    } catch (err) {
      setError({
        status: err?.response?.status ?? null,
        message: extractErrorMessage(
          err,
          'Could not perform natural-language movie search right now.'
        ),
      })
    } finally {
      setLoading(false)
    }
  }

  const handleKeyDown = (event) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault()
      handleSearch()
    }
  }

  const handleReset = () => {
    setQuery('')
    setLimit(10)
    setError(null)
    setResponse(null)
  }

  const filterChips = buildFilterChips(response?.filters)

  return (
    <section
      aria-label="Natural-language AI movie search"
      className="space-y-5"
    >
      <div className="rounded-3xl border border-purple-500/25 bg-[#0d1019]/95 p-5 shadow-2xl shadow-purple-950/25 backdrop-blur-xl sm:p-7">
        {/* Header */}
        <div className="flex flex-col gap-3 border-b border-white/[0.07] pb-5 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-3">
            <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-violet-500 to-purple-600 p-[1px]">
              <span className="flex h-full w-full items-center justify-center rounded-[11px] bg-[#0e101c]">
                <Search className="h-4 w-4 text-purple-300" />
              </span>
            </span>
            <div>
              <h2 className="font-display text-lg font-semibold text-white">
                Natural-Language Movie Search
              </h2>
              <p className="text-xs text-zinc-400">
                Search your MySQL catalog in plain English — Groq extracts safe structured filters, never raw SQL.
              </p>
            </div>
          </div>

          {(query || response || error) && (
            <button
              type="button"
              onClick={handleReset}
              disabled={loading}
              className="inline-flex w-fit items-center gap-1.5 rounded-full border border-white/10 bg-white/[0.04] px-3.5 py-1.5 text-xs font-medium text-zinc-300 transition hover:border-purple-400/40 hover:text-white disabled:opacity-50"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              Clear Search
            </button>
          )}
        </div>

        {/* Search form */}
        <form onSubmit={handleSearch} className="mt-5 space-y-4">
          <div>
            <div className="mb-1.5 flex items-center justify-between text-xs">
              <label
                htmlFor="natural-search-input"
                className="font-semibold uppercase tracking-[0.16em] text-zinc-400"
              >
                Describe the movies you want to find
              </label>
              <span className="text-[11px] text-zinc-500">
                {query.length}/500
              </span>
            </div>

            <textarea
              id="natural-search-input"
              rows={2}
              maxLength={500}
              value={query}
              onChange={(event) => {
                setQuery(event.target.value)
                if (error && !error.status) setError(null)
              }}
              onKeyDown={handleKeyDown}
              disabled={loading}
              placeholder="e.g., Find Telugu action movies released after 2020 with high ratings…"
              className="w-full resize-none rounded-2xl border border-white/10 bg-[#080a11] px-4 py-3 text-sm text-white placeholder-zinc-500 transition focus:border-purple-500/60 focus:outline-none focus:ring-2 focus:ring-purple-500/20 disabled:opacity-60"
            />
          </div>

          {/* Recent Search History (scoped per user) */}
          {recentSearches.length > 0 && (
            <div className="rounded-2xl border border-white/[0.06] bg-[#111422]/80 p-3">
              <div className="mb-2 flex items-center justify-between text-[11px] text-zinc-400">
                <span className="inline-flex items-center gap-1.5 font-medium text-zinc-300">
                  <History className="h-3.5 w-3.5 text-purple-400" />
                  Recent Searches
                </span>
                <button
                  type="button"
                  onClick={clearSearchHistory}
                  className="inline-flex items-center gap-1 text-[11px] text-zinc-500 transition hover:text-rose-300"
                >
                  <Trash2 className="h-3 w-3" />
                  Clear history
                </button>
              </div>
              <div className="flex flex-wrap gap-1.5">
                {recentSearches.map((item) => (
                  <button
                    key={item}
                    type="button"
                    disabled={loading}
                    onClick={() => {
                      setQuery(item)
                      setError(null)
                      handleSearch(null, item)
                    }}
                    className="rounded-full border border-purple-500/20 bg-purple-500/10 px-2.5 py-1 text-[11px] text-purple-100 transition hover:border-purple-400/45 hover:bg-purple-500/20 disabled:opacity-50"
                  >
                    {item}
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Example suggestions */}
          <div className="flex flex-wrap gap-2">
            {EXAMPLE_QUERIES.map((example) => (
              <button
                key={example}
                type="button"
                disabled={loading}
                onClick={() => {
                  setQuery(example)
                  setError(null)
                  handleSearch(null, example)
                }}
                className="rounded-full border border-white/10 bg-[#141724] px-3 py-1 text-[11px] text-zinc-300 transition hover:border-purple-400/45 hover:bg-purple-500/10 hover:text-purple-100 disabled:opacity-50"
              >
                {example}
              </button>
            ))}
          </div>

          {/* Controls */}
          <div className="flex flex-col gap-3 pt-1 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-center gap-3 text-xs text-zinc-400">
              <label htmlFor="natural-search-limit" className="shrink-0">
                Max results: <strong className="text-zinc-200">{limit}</strong>
              </label>
              <input
                id="natural-search-limit"
                type="range"
                min={1}
                max={20}
                value={limit}
                onChange={(event) => setLimit(Number(event.target.value))}
                disabled={loading}
                className="h-2 w-32 cursor-pointer appearance-none rounded-lg bg-white/10 accent-purple-500"
              />
            </div>

            <button
              type="submit"
              disabled={loading}
              className="inline-flex items-center justify-center gap-2 rounded-2xl bg-gradient-to-r from-purple-500 to-fuchsia-600 px-6 py-3 text-sm font-semibold text-white shadow-lg shadow-purple-700/30 transition hover:brightness-110 active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-60"
            >
              {loading ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Searching…
                </>
              ) : (
                <>
                  <Search className="h-4 w-4" />
                  Search Movies
                </>
              )}
            </button>
          </div>
        </form>

        {/* Extracted search criteria display */}
        {response?.filters && (
          <div className="mt-6 rounded-2xl border border-purple-500/25 bg-[#121524]/90 p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="inline-flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-[0.18em] text-purple-300">
                <Sparkles className="h-3.5 w-3.5" />
                Interpreted Search Criteria
              </div>
              <div className="flex flex-wrap items-center gap-2">
                {response.model && (
                  <span className="inline-flex items-center gap-1 rounded-md border border-purple-500/25 bg-purple-500/10 px-2 py-0.5 text-[10px] text-purple-300">
                    <Cpu className="h-2.5 w-2.5" />
                    {response.model}
                  </span>
                )}
                {response.usage?.total_tokens != null && (
                  <span className="rounded-md bg-white/[0.05] px-2 py-0.5 text-[10px] text-zinc-400">
                    {response.usage.total_tokens} tokens
                  </span>
                )}
              </div>
            </div>

            {response.filters.interpretation && (
              <p className="mt-2 text-xs leading-relaxed text-zinc-300">
                {response.filters.interpretation}
              </p>
            )}

            {filterChips.length > 0 && (
              <div className="mt-3 flex flex-wrap gap-2">
                {filterChips.map((chip) => (
                  <span
                    key={`${chip.label}-${chip.value}`}
                    className="rounded-lg border border-purple-400/25 bg-purple-500/10 px-2.5 py-1 text-[11px] text-purple-100"
                  >
                    <span className="text-purple-300/80">{chip.label}: </span>
                    <strong className="font-semibold">{chip.value}</strong>
                  </span>
                ))}
              </div>
            )}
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
          <button
            type="button"
            onClick={() => handleSearch()}
            disabled={loading}
            className="inline-flex w-fit items-center gap-1.5 rounded-full border border-rose-400/40 bg-rose-500/15 px-3.5 py-1.5 text-xs font-medium text-rose-100 hover:bg-rose-500/25"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            Retry
          </button>
        </div>
      )}

      {/* Results section */}
      {response && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-white/[0.08] bg-[#0e111b]/90 px-4 py-3 text-xs text-zinc-300">
            <div className="flex items-center gap-2">
              <Film className="h-4 w-4 text-purple-400" />
              <span>{response.message}</span>
            </div>
            <span className="rounded-full border border-purple-500/25 bg-purple-500/10 px-2.5 py-0.5 text-[11px] font-semibold text-purple-200">
              {response.total_results} {response.total_results === 1 ? 'result' : 'results'}
            </span>
          </div>

          {response.results?.length > 0 ? (
            <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
              {response.results.map((movie) => (
                <MovieCard
                  key={movie.id}
                  movie={{ ...movie, badge: 'Search Match' }}
                  aiReason={movie.match_reason}
                  aiReasonTitle="Why this movie matched"
                  accentVariant="purple"
                />
              ))}
            </div>
          ) : (
            <div className="flex flex-col items-center justify-center rounded-3xl border border-dashed border-purple-500/25 bg-[#0e111b]/70 px-6 py-12 text-center">
              <Database className="h-9 w-9 text-purple-400/70" />
              <h3 className="mt-3 font-display text-lg font-semibold text-white">
                {response.source === 'database_empty'
                  ? 'No Movies in Database Yet'
                  : 'No Matching Movies Found'}
              </h3>
              <p className="mt-1.5 max-w-lg text-sm leading-relaxed text-zinc-400">
                {response.message}
              </p>
            </div>
          )}
        </div>
      )}
    </section>
  )
}

export default NaturalMovieSearch
