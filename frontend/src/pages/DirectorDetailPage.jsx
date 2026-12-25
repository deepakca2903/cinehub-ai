import { useCallback, useEffect, useState } from 'react'
import {
  AlertCircle,
  ArrowLeft,
  Cpu,
  Download,
  Film,
  Globe2,
  Heart,
  Loader2,
  RefreshCw,
  Sparkles,
} from 'lucide-react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import MovieCard from '../components/MovieCard'
import { useAuth } from '../context/AuthContext'
import {
  extractErrorMessage,
  fetchDirectorDetail,
  fetchDirectorMovies,
  fetchSimilarStyleMovies,
  followDirectorApi,
  syncDirectorFromTmdb,
  unfollowDirectorApi,
} from '../services/api'

function saveRecentDirector(userId, director) {
  try {
    const key = `cinehub_recent_directors_${userId ?? 'guest'}`
    const raw = localStorage.getItem(key)
    const prev = raw ? JSON.parse(raw) : []
    const next = [
      { id: director.id, name: director.name },
      ...(Array.isArray(prev) ? prev : []).filter((d) => d.id !== director.id),
    ].slice(0, 6)
    localStorage.setItem(key, JSON.stringify(next))
  } catch {
    // Ignore storage issues
  }
}

function getInitials(name = '') {
  return name
    .replace(/\./g, '')
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((p) => p[0]?.toUpperCase() || '')
    .join('')
}

function DirectorDetailPage() {
  const { directorId } = useParams()
  const { isAuthenticated, user } = useAuth()
  const navigate = useNavigate()

  const [director, setDirector] = useState(null)
  const [moviesData, setMoviesData] = useState(null)
  const [similarData, setSimilarData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [syncing, setSyncing] = useState(false)
  const [favBusy, setFavBusy] = useState(false)

  // Filmography filters & sorting
  const [language, setLanguage] = useState('any')
  const [genre, setGenre] = useState('any')
  const [releasePeriod, setReleasePeriod] = useState('any')
  const [minRating, setMinRating] = useState('')
  const [sortBy, setSortBy] = useState('release_year')
  const [sortOrder, setSortOrder] = useState('desc')
  const [includeTmdb, setIncludeTmdb] = useState(false)

  const userId = user?.id

  const loadAll = useCallback(async () => {
    setError('')
    try {
      const [detail, films, similar] = await Promise.all([
        fetchDirectorDetail(directorId),
        fetchDirectorMovies(directorId, {
          language,
          genre,
          releasePeriod,
          minRating,
          sortBy,
          sortOrder,
          includeTmdb,
        }),
        fetchSimilarStyleMovies(directorId, 6),
      ])
      setDirector(detail)
      setMoviesData(films)
      setSimilarData(similar)
      saveRecentDirector(userId, detail)
    } catch (err) {
      setError(extractErrorMessage(err, 'Could not load director details.'))
    } finally {
      setLoading(false)
    }
  }, [directorId, genre, includeTmdb, language, minRating, releasePeriod, sortBy, sortOrder, userId])

  useEffect(() => {
    let cancelled = false

    Promise.all([
      fetchDirectorDetail(directorId),
      fetchDirectorMovies(directorId, {
        language,
        genre,
        releasePeriod,
        minRating,
        sortBy,
        sortOrder,
        includeTmdb,
      }),
      fetchSimilarStyleMovies(directorId, 6),
    ])
      .then(([detail, films, similar]) => {
        if (cancelled) return
        setDirector(detail)
        setMoviesData(films)
        setSimilarData(similar)
        saveRecentDirector(userId, detail)
        setLoading(false)
      })
      .catch((err) => {
        if (cancelled) return
        setError(extractErrorMessage(err, 'Could not load director details.'))
        setLoading(false)
      })

    return () => {
      cancelled = true
    }
  }, [directorId, genre, includeTmdb, language, minRating, releasePeriod, sortBy, sortOrder, userId])

  const handleToggleFavorite = async () => {
    if (!isAuthenticated) {
      navigate('/login', { state: { from: `/directors/${directorId}` } })
      return
    }
    if (!director) return
    setFavBusy(true)
    setNotice('')
    try {
      if (director.is_favorite) {
        await unfollowDirectorApi(director.id)
        setDirector((prev) => ({ ...prev, is_favorite: false }))
        setNotice(`Removed ${director.name} from your favourite directors.`)
      } else {
        await followDirectorApi(director.id)
        setDirector((prev) => ({ ...prev, is_favorite: true }))
        setNotice(`Added ${director.name} to your favourite directors.`)
      }
    } catch (err) {
      setError(extractErrorMessage(err, 'Could not update favourite director.'))
    } finally {
      setFavBusy(false)
    }
  }

  const handleSyncTmdb = async () => {
    if (!isAuthenticated) {
      navigate('/login', { state: { from: `/directors/${directorId}` } })
      return
    }
    setSyncing(true)
    setError('')
    setNotice('')
    try {
      const res = await syncDirectorFromTmdb(directorId, 30)
      setNotice(res.message)
      await loadAll()
    } catch (err) {
      setError(extractErrorMessage(err, 'TMDB sync failed. Check TMDB_API_KEY in backend/.env.'))
    } finally {
      setSyncing(false)
    }
  }

  if (loading && !director) {
    return (
      <div className="flex min-h-[60vh] items-center justify-center gap-3 text-sm text-zinc-400">
        <Loader2 className="h-6 w-6 animate-spin text-purple-400" />
        Loading director profile…
      </div>
    )
  }

  return (
    <div className="relative min-h-[calc(100vh-140px)] overflow-hidden bg-[#07080d]">
      <div className="pointer-events-none absolute inset-0" aria-hidden="true">
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top_left,_rgba(168,85,247,0.18)_0%,_rgba(88,28,135,0.10)_30%,_#07080d_72%)]" />
      </div>

      <section className="relative mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
        <Link
          to="/directors"
          className="mb-6 inline-flex items-center gap-1.5 text-xs font-medium text-purple-300 transition hover:text-purple-200"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Back to Explore by Director
        </Link>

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

        {director && (
          <div className="space-y-8">
            {/* Director Hero Header */}
            <div className="flex flex-col gap-6 rounded-3xl border border-purple-500/20 bg-[#0d1019]/95 p-6 shadow-2xl shadow-purple-950/25 md:flex-row md:p-8">
              <div className="h-44 w-36 shrink-0 overflow-hidden rounded-2xl border border-white/10 bg-[#141724] sm:h-52 sm:w-40">
                {director.profile_image_url ? (
                  <img
                    src={director.profile_image_url}
                    alt={director.name}
                    className="h-full w-full object-cover object-top"
                  />
                ) : (
                  <div className="flex h-full w-full flex-col items-center justify-center bg-gradient-to-br from-purple-950/60 to-[#0d1019] font-display text-3xl font-bold text-purple-200">
                    {getInitials(director.name)}
                  </div>
                )}
              </div>

              <div className="flex flex-1 flex-col justify-between gap-4">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="inline-flex items-center gap-1 rounded-full border border-purple-400/30 bg-purple-500/15 px-3 py-0.5 text-[11px] font-semibold uppercase tracking-wider text-purple-200">
                      <Globe2 className="h-3 w-3" />
                      {director.region === 'indian' ? 'Indian Cinema' : 'International'}
                    </span>
                    <span className="rounded-full border border-white/10 bg-white/[0.04] px-2.5 py-0.5 text-[11px] text-zinc-300">
                      {director.movie_count} local {director.movie_count === 1 ? 'movie' : 'movies'}
                    </span>
                    {director.nationality && (
                      <span className="text-xs text-zinc-400">{director.nationality}</span>
                    )}
                  </div>

                  <h1 className="mt-3 font-display text-3xl font-extrabold tracking-tight text-white sm:text-4xl">
                    {director.name}
                  </h1>

                  <p className="mt-2.5 max-w-3xl text-sm leading-relaxed text-zinc-300">
                    {director.biography ||
                      'Live biography is not synced from TMDB yet. Add TMDB_API_KEY in backend/.env and click Sync from TMDB to load the official biography, portrait, and complete directing filmography.'}
                  </p>

                  {/* Editable Style Profile */}
                  {director.style_profile && (
                    <div className="mt-4 rounded-2xl border border-purple-500/20 bg-purple-950/20 p-3.5">
                      <p className="text-[10px] font-semibold uppercase tracking-[0.18em] text-purple-300">
                        Editable Filmmaking Style Metadata
                      </p>
                      <div className="mt-2 flex flex-wrap gap-1.5">
                        {(director.style_profile.traits || []).map((trait) => (
                          <span
                            key={trait}
                            className="rounded-full border border-purple-400/30 bg-purple-500/15 px-2.5 py-0.5 text-[11px] text-purple-100"
                          >
                            {trait}
                          </span>
                        ))}
                        {(director.style_profile.themes || []).slice(0, 6).map((theme) => (
                          <span
                            key={theme}
                            className="rounded-full border border-white/10 bg-white/[0.05] px-2.5 py-0.5 text-[11px] text-zinc-300"
                          >
                            {theme}
                          </span>
                        ))}
                      </div>
                      <p className="mt-2 text-[10px] text-zinc-500">
                        {director.style_profile.note}
                      </p>
                    </div>
                  )}
                </div>

                <div className="flex flex-wrap items-center gap-2.5">
                  <button
                    type="button"
                    disabled={favBusy}
                    onClick={handleToggleFavorite}
                    className={`inline-flex items-center gap-2 rounded-2xl border px-5 py-2.5 text-xs font-semibold transition ${
                      director.is_favorite
                        ? 'border-pink-400/50 bg-pink-500/20 text-pink-200 hover:bg-pink-500/30'
                        : 'border-white/12 bg-white/[0.05] text-zinc-200 hover:border-pink-400/45 hover:text-pink-200'
                    }`}
                  >
                    <Heart className={`h-4 w-4 ${director.is_favorite ? 'fill-pink-400' : ''}`} />
                    {director.is_favorite ? 'Following' : 'Follow Director'}
                  </button>

                  <button
                    type="button"
                    disabled={syncing}
                    onClick={handleSyncTmdb}
                    className="inline-flex items-center gap-2 rounded-2xl bg-gradient-to-r from-purple-500 to-violet-600 px-5 py-2.5 text-xs font-semibold text-white transition hover:brightness-110 disabled:opacity-60"
                  >
                    {syncing ? (
                      <Loader2 className="h-4 w-4 animate-spin" />
                    ) : (
                      <Download className="h-4 w-4" />
                    )}
                    {syncing ? 'Syncing TMDB…' : 'Sync / Import from TMDB'}
                  </button>
                </div>
              </div>
            </div>

            {/* Filmography Section */}
            <section className="space-y-4">
              <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
                <div>
                  <h2 className="flex items-center gap-2 font-display text-2xl font-bold text-white">
                    <Film className="h-5 w-5 text-purple-400" />
                    Filmography
                  </h2>
                  {moviesData && (
                    <p className="mt-1 text-xs text-zinc-400">{moviesData.message}</p>
                  )}
                </div>

                {/* Filters & sorting */}
                <div className="flex flex-wrap items-center gap-2 text-xs">
                  <select
                    value={language}
                    onChange={(e) => setLanguage(e.target.value)}
                    aria-label="Filter by language"
                    className="rounded-xl border border-white/10 bg-[#0e111b] px-3 py-2 text-white"
                  >
                    <option value="any">All Languages</option>
                    {(moviesData?.available_languages || []).map((lang) => (
                      <option key={lang} value={lang}>{lang}</option>
                    ))}
                  </select>

                  <select
                    value={genre}
                    onChange={(e) => setGenre(e.target.value)}
                    aria-label="Filter by genre"
                    className="rounded-xl border border-white/10 bg-[#0e111b] px-3 py-2 text-white"
                  >
                    <option value="any">All Genres</option>
                    {(moviesData?.available_genres || []).map((g) => (
                      <option key={g} value={g}>{g}</option>
                    ))}
                  </select>

                  <select
                    value={releasePeriod}
                    onChange={(e) => setReleasePeriod(e.target.value)}
                    aria-label="Filter by era"
                    className="rounded-xl border border-white/10 bg-[#0e111b] px-3 py-2 text-white"
                  >
                    <option value="any">Any Era</option>
                    <option value="classic">Before 2000</option>
                    <option value="2000s">2000s</option>
                    <option value="2010s">2010s</option>
                    <option value="modern">2020+</option>
                  </select>

                  <input
                    type="number"
                    min="0"
                    max="10"
                    step="0.5"
                    value={minRating}
                    onChange={(e) => setMinRating(e.target.value)}
                    placeholder="Min ★"
                    className="w-20 rounded-xl border border-white/10 bg-[#0e111b] px-2.5 py-2 text-white placeholder-zinc-500"
                  />

                  <select
                    value={`${sortBy}:${sortOrder}`}
                    onChange={(e) => {
                      const [sb, so] = e.target.value.split(':')
                      setSortBy(sb)
                      setSortOrder(so)
                    }}
                    aria-label="Sort filmography"
                    className="rounded-xl border border-white/10 bg-[#0e111b] px-3 py-2 text-white"
                  >
                    <option value="release_year:desc">Newest First</option>
                    <option value="release_year:asc">Oldest First</option>
                    <option value="rating:desc">Highest Rated</option>
                    <option value="popularity:desc">Most Popular</option>
                    <option value="title:asc">Title A–Z</option>
                  </select>

                  {director.tmdb_configured && director.tmdb_person_id && (
                    <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-xl border border-white/10 bg-[#0e111b] px-3 py-2 text-zinc-300">
                      <input
                        type="checkbox"
                        checked={includeTmdb}
                        onChange={(e) => setIncludeTmdb(e.target.checked)}
                        className="accent-purple-500"
                      />
                      Include TMDB
                    </label>
                  )}
                </div>
              </div>

              {moviesData?.movies?.length > 0 ? (
                <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
                  {moviesData.movies.map((movie) => (
                    <MovieCard
                      key={movie.id ? `db-${movie.id}` : `tmdb-${movie.tmdb_id}`}
                      movie={{
                        ...movie,
                        badge: movie.in_local_db ? 'In Catalog' : 'On TMDB',
                      }}
                      accentVariant="purple"
                    />
                  ))}
                </div>
              ) : (
                <div className="rounded-3xl border border-dashed border-purple-500/25 bg-[#0e111b]/70 px-6 py-12 text-center text-sm text-zinc-400">
                  {moviesData?.message || 'No movies found for this director.'}
                </div>
              )}
            </section>

            {/* "If You Like This Director" TF-IDF Similar Style Engine */}
            <section className="space-y-4 border-t border-white/[0.07] pt-8">
              <div className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
                <div>
                  <div className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-[0.18em] text-purple-300">
                    <Sparkles className="h-3.5 w-3.5" />
                    If You Like {director.name}
                  </div>
                  <h2 className="mt-1 font-display text-2xl font-bold text-white">
                    Similar Filmmaking Characteristics
                  </h2>
                  <p className="mt-1 max-w-2xl text-xs text-zinc-400">
                    {similarData?.note}
                  </p>
                </div>

                {similarData?.method && (
                  <span className="inline-flex w-fit items-center gap-1.5 rounded-full border border-purple-500/25 bg-purple-500/10 px-3 py-1 text-[11px] text-purple-200">
                    <Cpu className="h-3.5 w-3.5" />
                    {similarData.method}
                  </span>
                )}
              </div>

              {similarData?.recommendations?.length > 0 ? (
                <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
                  {similarData.recommendations.map((movie) => (
                    <MovieCard
                      key={movie.id}
                      movie={{
                        ...movie,
                        badge: `${Math.round(movie.similarity_score * 100)}% Match`,
                      }}
                      aiReason={movie.explanation}
                      aiReasonTitle={
                        movie.directors?.length
                          ? `Directed by ${movie.directors.join(', ')}`
                          : 'TF-IDF Style Similarity'
                      }
                      accentVariant="purple"
                    />
                  ))}
                </div>
              ) : (
                <div className="flex items-center justify-center gap-2 rounded-3xl border border-dashed border-white/10 bg-[#0e111b]/70 px-6 py-10 text-sm text-zinc-400">
                  <RefreshCw className="h-4 w-4 text-zinc-500" />
                  Not enough catalog movies with overlapping terms yet. Import more films from TMDB to expand similarity matches.
                </div>
              )}
            </section>
          </div>
        )}
      </section>
    </div>
  )
}

export default DirectorDetailPage
