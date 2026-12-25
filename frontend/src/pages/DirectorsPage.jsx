import { useCallback, useEffect, useState } from 'react'
import {
  AlertCircle,
  Clapperboard,
  Download,
  Globe2,
  Heart,
  History,
  Loader2,
  Search,
  Sparkles,
  X,
} from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'
import DirectorCard from '../components/DirectorCard'
import { useAuth } from '../context/AuthContext'
import {
  extractErrorMessage,
  fetchDirectors,
  followDirectorApi,
  importDirectorFromTmdb,
  searchDirectorsApi,
  unfollowDirectorApi,
} from '../services/api'

const TABS = [
  { id: 'all', label: 'All Directors' },
  { id: 'popular', label: 'Popular' },
  { id: 'international', label: 'International' },
  { id: 'indian', label: 'Indian Cinema' },
  { id: 'favorites', label: 'Favourites' },
]

const LANGUAGE_FILTERS = [
  'any',
  'English',
  'Telugu',
  'Kannada',
  'Tamil',
  'Malayalam',
  'Hindi',
  'Korean',
  'French',
  'Spanish',
]

function readRecentDirectors(userId) {
  try {
    const raw = localStorage.getItem(`cinehub_recent_directors_${userId ?? 'guest'}`)
    const parsed = raw ? JSON.parse(raw) : []
    return Array.isArray(parsed) ? parsed.slice(0, 6) : []
  } catch {
    return []
  }
}

function DirectorsPage() {
  const { isAuthenticated, user } = useAuth()
  const navigate = useNavigate()

  const [activeTab, setActiveTab] = useState('all')
  const [language, setLanguage] = useState('any')
  const [directors, setDirectors] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [busyFavId, setBusyFavId] = useState(null)

  const [searchInput, setSearchInput] = useState('')
  const [searchLoading, setSearchLoading] = useState(false)
  const [searchResult, setSearchResult] = useState(null)
  const [importingTmdbId, setImportingTmdbId] = useState(null)
  const [notice, setNotice] = useState('')

  const recentDirectors = readRecentDirectors(user?.id)

  const loadDirectors = useCallback(async () => {
    setError('')
    try {
      const data = await fetchDirectors({
        region:
          activeTab === 'international' || activeTab === 'indian'
            ? activeTab
            : null,
        language,
        popular: activeTab === 'popular',
        favoritesOnly: activeTab === 'favorites',
      })
      setDirectors(data || [])
    } catch (err) {
      setError(extractErrorMessage(err, 'Could not load directors.'))
      setDirectors([])
    } finally {
      setLoading(false)
    }
  }, [activeTab, language])

  useEffect(() => {
    if (activeTab === 'favorites' && !isAuthenticated) {
      return
    }
    let cancelled = false

    fetchDirectors({
      region:
        activeTab === 'international' || activeTab === 'indian'
          ? activeTab
          : null,
      language,
      popular: activeTab === 'popular',
      favoritesOnly: activeTab === 'favorites',
    })
      .then((data) => {
        if (cancelled) return
        setDirectors(data || [])
        setLoading(false)
      })
      .catch((err) => {
        if (cancelled) return
        setError(extractErrorMessage(err, 'Could not load directors.'))
        setDirectors([])
        setLoading(false)
      })

    return () => {
      cancelled = true
    }
  }, [activeTab, isAuthenticated, language])

  const handleToggleFavorite = async (director) => {
    if (!isAuthenticated) {
      navigate('/login', { state: { from: '/directors' } })
      return
    }
    setBusyFavId(director.id)
    setNotice('')
    try {
      if (director.is_favorite) {
        await unfollowDirectorApi(director.id)
        setNotice(`Removed ${director.name} from your favourite directors.`)
      } else {
        await followDirectorApi(director.id)
        setNotice(`Added ${director.name} to your favourite directors.`)
      }
      await loadDirectors()
      if (searchResult) {
        setSearchResult((prev) => ({
          ...prev,
          local_results: prev.local_results.map((d) =>
            d.id === director.id ? { ...d, is_favorite: !director.is_favorite } : d
          ),
        }))
      }
    } catch (err) {
      setError(extractErrorMessage(err, 'Could not update favourite director.'))
    } finally {
      setBusyFavId(null)
    }
  }

  const handleSearch = async (event) => {
    event.preventDefault()
    const trimmed = searchInput.trim()
    if (!trimmed) {
      setSearchResult(null)
      return
    }
    setSearchLoading(true)
    setError('')
    try {
      const data = await searchDirectorsApi(trimmed, true)
      setSearchResult(data)
    } catch (err) {
      setError(extractErrorMessage(err, 'Director search failed.'))
    } finally {
      setSearchLoading(false)
    }
  }

  const handleImportFromTmdb = async (person) => {
    if (!isAuthenticated) {
      navigate('/login', { state: { from: '/directors' } })
      return
    }
    setImportingTmdbId(person.tmdb_person_id)
    setError('')
    setNotice('')
    try {
      const res = await importDirectorFromTmdb(person.tmdb_person_id)
      setNotice(res.message)
      navigate(`/directors/${res.director.id}`)
    } catch (err) {
      setError(extractErrorMessage(err, 'Could not import director from TMDB.'))
    } finally {
      setImportingTmdbId(null)
    }
  }

  return (
    <div className="relative min-h-[calc(100vh-140px)] overflow-hidden bg-[#07080d]">
      <div className="pointer-events-none absolute inset-0" aria-hidden="true">
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top_right,_rgba(168,85,247,0.18)_0%,_rgba(88,28,135,0.10)_30%,_#07080d_70%)]" />
        <div className="cinema-grain absolute inset-0 opacity-20" />
      </div>

      <section className="relative mx-auto max-w-7xl px-4 py-10 sm:px-6 sm:py-12 lg:px-8">
        {/* Header */}
        <div className="mb-8 flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
          <div>
            <div className="inline-flex items-center gap-2 rounded-full border border-purple-500/30 bg-purple-500/10 px-3.5 py-1 text-xs font-semibold uppercase tracking-[0.18em] text-purple-200">
              <Clapperboard className="h-3.5 w-3.5 text-purple-400" />
              Explore by Director &amp; Style
            </div>
            <h1 className="mt-4 font-display text-3xl font-extrabold tracking-tight text-white sm:text-4xl lg:text-5xl">
              Discover Master{' '}
              <span className="bg-gradient-to-r from-purple-300 via-violet-400 to-fuchsia-400 bg-clip-text text-transparent">
                Filmmakers
              </span>
            </h1>
            <p className="mt-2.5 max-w-2xl text-sm leading-relaxed text-zinc-400 sm:text-base">
              Browse 35 curated international and Indian directors, search TMDB for more, follow your favourites, and explore films with similar characteristics via TF-IDF cosine similarity.
            </p>
          </div>

          <form onSubmit={handleSearch} className="flex w-full gap-2 md:w-96">
            <div className="relative flex-1">
              <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-zinc-400" />
              <input
                type="text"
                value={searchInput}
                onChange={(event) => setSearchInput(event.target.value)}
                placeholder="Search directors (local + TMDB)…"
                aria-label="Search directors"
                className="w-full rounded-2xl border border-white/12 bg-[#0e111b]/90 py-2.5 pl-10 pr-9 text-sm text-white placeholder-zinc-500 focus:border-purple-500/60 focus:outline-none"
              />
              {searchInput && (
                <button
                  type="button"
                  onClick={() => {
                    setSearchInput('')
                    setSearchResult(null)
                  }}
                  aria-label="Clear search"
                  className="absolute right-2.5 top-1/2 -translate-y-1/2 rounded-full p-1 text-zinc-400 hover:text-white"
                >
                  <X className="h-3.5 w-3.5" />
                </button>
              )}
            </div>
            <button
              type="submit"
              disabled={searchLoading}
              className="rounded-2xl bg-gradient-to-r from-purple-500 to-violet-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:brightness-110 disabled:opacity-60"
            >
              {searchLoading ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Search'}
            </button>
          </form>
        </div>

        {/* Notice / Error banners */}
        {notice && (
          <div className="mb-5 rounded-2xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-xs text-emerald-200">
            {notice}
          </div>
        )}
        {error && (
          <div role="alert" className="mb-5 flex items-center gap-2 rounded-2xl border border-rose-500/35 bg-rose-500/10 px-4 py-3 text-sm text-rose-200">
            <AlertCircle className="h-4 w-4 shrink-0 text-rose-400" />
            <span>{error}</span>
          </div>
        )}

        {/* Recently viewed directors */}
        {recentDirectors.length > 0 && !searchResult && (
          <div className="mb-7 rounded-2xl border border-white/[0.07] bg-[#0e111b]/85 p-4">
            <div className="mb-2.5 flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.16em] text-purple-300">
              <History className="h-3.5 w-3.5" />
              Recently Viewed Directors
            </div>
            <div className="flex flex-wrap gap-2">
              {recentDirectors.map((item) => (
                <Link
                  key={item.id}
                  to={`/directors/${item.id}`}
                  className="rounded-full border border-purple-500/25 bg-purple-500/10 px-3 py-1 text-xs text-purple-100 transition hover:border-purple-400/50 hover:bg-purple-500/20"
                >
                  {item.name}
                </Link>
              ))}
            </div>
          </div>
        )}

        {/* Search Results view */}
        {searchResult ? (
          <div className="space-y-8">
            <div className="flex items-center justify-between">
              <h2 className="font-display text-xl font-semibold text-white">
                Search results for &ldquo;{searchResult.query}&rdquo;
              </h2>
              <button
                type="button"
                onClick={() => {
                  setSearchResult(null)
                  setSearchInput('')
                }}
                className="text-xs font-medium text-purple-300 hover:text-purple-200"
              >
                Back to browse
              </button>
            </div>

            {searchResult.local_results.length > 0 ? (
              <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
                {searchResult.local_results.map((director) => (
                  <DirectorCard
                    key={director.id}
                    director={director}
                    onToggleFavorite={handleToggleFavorite}
                    busyFavorite={busyFavId === director.id}
                  />
                ))}
              </div>
            ) : (
              <p className="rounded-2xl border border-dashed border-white/10 bg-[#0e111b]/70 px-5 py-8 text-center text-sm text-zinc-400">
                No local directors matched &ldquo;{searchResult.query}&rdquo;.
              </p>
            )}

            {/* Live TMDB Results */}
            <div className="rounded-3xl border border-white/[0.08] bg-[#0e111b]/85 p-5">
              <div className="mb-3 flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.16em] text-purple-300">
                <Globe2 className="h-4 w-4" />
                Live TMDB People Search
              </div>
              {searchResult.tmdb_message && (
                <p className="text-xs text-zinc-400">{searchResult.tmdb_message}</p>
              )}
              {searchResult.tmdb_results?.length > 0 && (
                <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
                  {searchResult.tmdb_results.map((person) => (
                    <div
                      key={person.tmdb_person_id}
                      className="flex items-center justify-between gap-3 rounded-2xl border border-white/[0.07] bg-[#141724] p-3"
                    >
                      <div className="min-w-0">
                        <p className="truncate text-sm font-semibold text-white">{person.name}</p>
                        <p className="truncate text-[11px] text-zinc-400">
                          {person.known_for_department}
                          {person.known_for?.length ? ` · ${person.known_for.slice(0, 2).join(', ')}` : ''}
                        </p>
                      </div>
                      {person.in_local_db && person.local_director_id ? (
                        <Link
                          to={`/directors/${person.local_director_id}`}
                          className="shrink-0 rounded-lg border border-emerald-500/30 bg-emerald-500/15 px-3 py-1.5 text-[11px] font-medium text-emerald-200"
                        >
                          Open
                        </Link>
                      ) : (
                        <button
                          type="button"
                          disabled={importingTmdbId === person.tmdb_person_id}
                          onClick={() => handleImportFromTmdb(person)}
                          className="inline-flex shrink-0 items-center gap-1 rounded-lg bg-purple-600 px-3 py-1.5 text-[11px] font-semibold text-white hover:bg-purple-500 disabled:opacity-60"
                        >
                          {importingTmdbId === person.tmdb_person_id ? (
                            <Loader2 className="h-3.5 w-3.5 animate-spin" />
                          ) : (
                            <Download className="h-3.5 w-3.5" />
                          )}
                          Import
                        </button>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        ) : (
          <>
            {/* Tabs & language filter */}
            <div className="mb-7 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
              <div
                role="tablist"
                aria-label="Director categories"
                className="flex flex-wrap gap-1.5 rounded-2xl border border-white/[0.08] bg-[#0e111b]/90 p-1.5"
              >
                {TABS.map((tab) => {
                  const active = activeTab === tab.id
                  return (
                    <button
                      key={tab.id}
                      type="button"
                      role="tab"
                      aria-selected={active}
                      onClick={() => setActiveTab(tab.id)}
                      className={`inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-medium transition sm:text-sm ${
                        active
                          ? 'bg-gradient-to-r from-purple-500 to-violet-600 text-white shadow-md shadow-purple-700/30'
                          : 'text-zinc-400 hover:bg-white/[0.05] hover:text-white'
                      }`}
                    >
                      {tab.id === 'favorites' && <Heart className="h-3.5 w-3.5" />}
                      {tab.id === 'popular' && <Sparkles className="h-3.5 w-3.5" />}
                      {tab.label}
                    </button>
                  )
                })}
              </div>

              <select
                value={language}
                onChange={(event) => setLanguage(event.target.value)}
                aria-label="Filter directors by language"
                className="w-fit rounded-xl border border-white/10 bg-[#0e111b] px-3.5 py-2 text-xs text-white focus:border-purple-500/60 focus:outline-none"
              >
                {LANGUAGE_FILTERS.map((lang) => (
                  <option key={lang} value={lang} className="bg-[#0e111b]">
                    {lang === 'any' ? 'All Languages' : lang}
                  </option>
                ))}
              </select>
            </div>

            {activeTab === 'favorites' && !isAuthenticated ? (
              <div className="flex flex-col items-center justify-center rounded-3xl border border-dashed border-purple-500/25 bg-[#0e111b]/70 px-6 py-16 text-center">
                <Heart className="h-10 w-10 text-purple-400/70" />
                <h2 className="mt-4 font-display text-lg font-semibold text-white">
                  Sign in to view your favourite directors
                </h2>
                <Link
                  to="/login"
                  state={{ from: '/directors' }}
                  className="mt-5 rounded-full bg-gradient-to-r from-purple-500 to-fuchsia-600 px-6 py-2.5 text-sm font-semibold text-white"
                >
                  Log In
                </Link>
              </div>
            ) : loading ? (
              <div className="flex items-center justify-center gap-3 py-20 text-sm text-zinc-400">
                <Loader2 className="h-6 w-6 animate-spin text-purple-400" />
                Loading directors…
              </div>
            ) : directors.length > 0 ? (
              <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
                {directors.map((director) => (
                  <DirectorCard
                    key={director.id}
                    director={director}
                    onToggleFavorite={handleToggleFavorite}
                    busyFavorite={busyFavId === director.id}
                  />
                ))}
              </div>
            ) : (
              <div className="rounded-3xl border border-dashed border-white/10 bg-[#0e111b]/70 px-6 py-16 text-center text-sm text-zinc-400">
                {activeTab === 'favorites'
                  ? 'You have not followed any directors yet. Click the heart icon on any director card to follow them.'
                  : 'No directors matched your current filter.'}
              </div>
            )}
          </>
        )}
      </section>
    </div>
  )
}

export default DirectorsPage
