import { useCallback, useEffect, useMemo, useState } from 'react'
import {
  AlertCircle,
  Check,
  CheckCircle2,
  Cpu,
  Database,
  Eye,
  EyeOff,
  Film,
  Heart,
  Loader2,
  RefreshCw,
  Save,
  Sparkles,
  Star,
  ThumbsDown,
  ThumbsUp,
  Trash2,
  UserCog,
} from 'lucide-react'
import {
  deleteMovieFeedback,
  extractErrorMessage,
  fetchAvailableMovies,
  fetchPersonalizedRecommendations,
  fetchUserFeedback,
  fetchUserPreferences,
  fetchWatchHistory,
  markMovieAsWatched,
  removeMovieFromHistory,
  saveMovieFeedback,
  saveUserPreferences,
} from '../services/api'
import MovieCard from './MovieCard'

const GENRE_OPTIONS = [
  'Action',
  'Comedy',
  'Drama',
  'Crime',
  'Horror',
  'Romance',
  'Thriller',
  'Science Fiction',
  'Adventure',
  'War',
]

const LANGUAGE_OPTIONS = [
  'English',
  'Hindi',
  'Telugu',
  'Kannada',
  'Tamil',
  'Malayalam',
  'Japanese',
  'Korean',
  'Spanish',
  'French',
]

const MOVIE_TYPE_OPTIONS = [
  { value: 'blockbuster', label: 'Blockbuster' },
  { value: 'critically acclaimed', label: 'Critically Acclaimed' },
  { value: 'classic', label: 'Classic' },
  { value: 'modern', label: 'Modern' },
  { value: 'short runtime', label: 'Short Runtime' },
  { value: 'epic', label: 'Epic' },
  { value: 'feel-good', label: 'Feel-Good' },
  { value: 'mind-bending', label: 'Mind-Bending' },
]

const RELEASE_PERIOD_OPTIONS = [
  { value: 'any', label: 'Any Era' },
  { value: 'classic', label: 'Classic (Before 2000)' },
  { value: '2000s', label: '2000s (2000–2009)' },
  { value: '2010s', label: '2010s (2010–2019)' },
  { value: 'modern', label: 'Modern (2020+)' },
]

function toggleListItem(list, item) {
  const lower = item.toLowerCase()
  const exists = list.some((entry) => entry.toLowerCase() === lower)
  if (exists) {
    return list.filter((entry) => entry.toLowerCase() !== lower)
  }
  return [...list, item]
}

function PersonalizedRecommendations() {
  // Loaded server state
  const [catalog, setCatalog] = useState([])
  const [watchHistory, setWatchHistory] = useState([])
  const [feedbackList, setFeedbackList] = useState([])
  const [bootstrapping, setBootstrapping] = useState(true)
  const [loadError, setLoadError] = useState('')

  // Editable preferences form
  const [favGenres, setFavGenres] = useState([])
  const [prefLanguages, setPrefLanguages] = useState([])
  const [prefMovieTypes, setPrefMovieTypes] = useState([])
  const [releasePeriod, setReleasePeriod] = useState('any')
  const [minRating, setMinRating] = useState('')
  const [maxRating, setMaxRating] = useState('')
  const [savingPrefs, setSavingPrefs] = useState(false)
  const [prefsFeedback, setPrefsFeedback] = useState(null) // { type: 'ok' | 'error', text }

  // Watch/Feedback quick add
  const [selectedMovieId, setSelectedMovieId] = useState('')
  const [quickRating, setQuickRating] = useState('8')
  const [actionBusyId, setActionBusyId] = useState(null)
  const [actionMessage, setActionMessage] = useState(null)

  // Personalized recommendations state
  const [limit, setLimit] = useState(5)
  const [excludeWatched, setExcludeWatched] = useState(true)
  const [recLoading, setRecLoading] = useState(false)
  const [recError, setRecError] = useState(null)
  const [recResult, setRecResult] = useState(null)

  const applyPreferences = useCallback((prefs) => {
    setFavGenres(prefs?.favorite_genres || [])
    setPrefLanguages(prefs?.preferred_languages || [])
    setPrefMovieTypes(prefs?.preferred_movie_types || [])
    setReleasePeriod(prefs?.release_period || 'any')
    setMinRating(prefs?.min_rating != null ? String(prefs.min_rating) : '')
    setMaxRating(prefs?.max_rating != null ? String(prefs.max_rating) : '')
  }, [])

  useEffect(() => {
    let cancelled = false

    Promise.all([
      fetchAvailableMovies(),
      fetchUserPreferences(),
      fetchWatchHistory(),
      fetchUserFeedback(),
    ])
      .then(([moviesData, prefsData, historyData, fbData]) => {
        if (cancelled) return
        setCatalog(moviesData || [])
        applyPreferences(prefsData)
        setWatchHistory(historyData || [])
        setFeedbackList(fbData || [])
        if (moviesData?.length > 0) {
          setSelectedMovieId(String(moviesData[0].id))
        }
        setBootstrapping(false)
      })
      .catch((err) => {
        if (cancelled) return
        setLoadError(
          extractErrorMessage(err, 'Could not load your personalized profile data.')
        )
        setBootstrapping(false)
      })

    return () => {
      cancelled = true
    }
  }, [applyPreferences])

  const watchedIdSet = useMemo(
    () => new Set(watchHistory.map((item) => item.movie_id)),
    [watchHistory]
  )

  const feedbackByMovieId = useMemo(() => {
    const map = new Map()
    feedbackList.forEach((item) => map.set(item.movie_id, item))
    return map
  }, [feedbackList])

  const favoriteItems = useMemo(
    () => feedbackList.filter((item) => item.is_favorite),
    [feedbackList]
  )

  const refreshProfileCollections = useCallback(async () => {
    const [historyData, fbData] = await Promise.all([
      fetchWatchHistory(),
      fetchUserFeedback(),
    ])
    setWatchHistory(historyData || [])
    setFeedbackList(fbData || [])
  }, [])

  const handleSavePreferences = async (event) => {
    event.preventDefault()
    if (savingPrefs) return

    const parsedMin = minRating === '' ? null : Number(minRating)
    const parsedMax = maxRating === '' ? null : Number(maxRating)
    if (parsedMin !== null && parsedMax !== null && parsedMin > parsedMax) {
      setPrefsFeedback({
        type: 'error',
        text: 'Minimum rating cannot be higher than maximum rating.',
      })
      return
    }

    setSavingPrefs(true)
    setPrefsFeedback(null)
    try {
      const saved = await saveUserPreferences({
        favorite_genres: favGenres,
        preferred_languages: prefLanguages,
        preferred_movie_types: prefMovieTypes,
        release_period: releasePeriod,
        min_rating: parsedMin,
        max_rating: parsedMax,
      })
      applyPreferences(saved)
      setPrefsFeedback({
        type: 'ok',
        text: 'Preferences saved! Refresh recommendations to apply them.',
      })
    } catch (err) {
      setPrefsFeedback({
        type: 'error',
        text: extractErrorMessage(err, 'Failed to save preferences.'),
      })
    } finally {
      setSavingPrefs(false)
    }
  }

  const handleToggleWatched = async (movieId) => {
    if (actionBusyId !== null) return
    setActionBusyId(movieId)
    setActionMessage(null)
    try {
      if (watchedIdSet.has(movieId)) {
        await removeMovieFromHistory(movieId)
        setActionMessage('Removed movie from watch history.')
      } else {
        await markMovieAsWatched(movieId)
        setActionMessage('Marked movie as watched.')
      }
      await refreshProfileCollections()
    } catch (err) {
      setActionMessage(extractErrorMessage(err, 'Could not update watch history.'))
    } finally {
      setActionBusyId(null)
    }
  }

  const handleFeedbackUpdate = async (movieId, updates) => {
    if (actionBusyId !== null) return
    setActionBusyId(movieId)
    setActionMessage(null)
    const current = feedbackByMovieId.get(movieId)
    const nextRating = updates.rating !== undefined ? updates.rating : (current?.rating ?? null)
    const nextReaction = updates.reaction !== undefined ? updates.reaction : (current?.reaction ?? null)
    const nextFavorite = updates.isFavorite !== undefined ? updates.isFavorite : (current?.is_favorite ?? false)

    try {
      await saveMovieFeedback(movieId, {
        rating: nextRating,
        reaction: nextReaction,
        isFavorite: nextFavorite,
      })
      setActionMessage('Updated your movie feedback.')
      await refreshProfileCollections()
    } catch (err) {
      setActionMessage(extractErrorMessage(err, 'Could not save feedback.'))
    } finally {
      setActionBusyId(null)
    }
  }

  const handleRemoveFeedback = async (movieId) => {
    if (actionBusyId !== null) return
    setActionBusyId(movieId)
    setActionMessage(null)
    try {
      await deleteMovieFeedback(movieId)
      setActionMessage('Removed movie feedback.')
      await refreshProfileCollections()
    } catch (err) {
      setActionMessage(extractErrorMessage(err, 'Could not remove feedback.'))
    } finally {
      setActionBusyId(null)
    }
  }

  const handleGeneratePersonalized = async () => {
    if (recLoading) return
    setRecLoading(true)
    setRecError(null)
    try {
      const data = await fetchPersonalizedRecommendations({
        limit,
        excludeWatched,
      })
      setRecResult(data)
    } catch (err) {
      setRecError({
        status: err?.response?.status ?? null,
        message: extractErrorMessage(
          err,
          'Could not generate personalized recommendations right now.'
        ),
      })
    } finally {
      setRecLoading(false)
    }
  }

  if (bootstrapping) {
    return (
      <div className="flex items-center justify-center gap-3 rounded-3xl border border-purple-500/20 bg-[#0d1019]/90 px-6 py-12 text-sm text-zinc-400">
        <Loader2 className="h-5 w-5 animate-spin text-purple-400" />
        Loading your preferences, watch history, and ratings…
      </div>
    )
  }

  return (
    <section
      aria-label="Personalized AI movie recommendations"
      className="space-y-6"
    >
      {loadError && (
        <div
          role="alert"
          className="flex items-start gap-2.5 rounded-2xl border border-rose-500/35 bg-rose-500/10 p-4 text-sm text-rose-200"
        >
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-400" />
          <span>{loadError}</span>
        </div>
      )}

      {/* 1. User Preference Profile */}
      <form
        onSubmit={handleSavePreferences}
        className="rounded-3xl border border-purple-500/25 bg-[#0d1019]/95 p-5 shadow-2xl shadow-purple-950/25 backdrop-blur-xl sm:p-7"
      >
        <div className="flex flex-col gap-3 border-b border-white/[0.07] pb-5 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-3">
            <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-purple-500 to-fuchsia-600 p-[1px]">
              <span className="flex h-full w-full items-center justify-center rounded-[11px] bg-[#0e101c]">
                <UserCog className="h-4 w-4 text-purple-300" />
              </span>
            </span>
            <div>
              <h2 className="font-display text-lg font-semibold text-white">
                Your Personalized Taste Profile
              </h2>
              <p className="text-xs text-zinc-400">
                Save your favorite genres, languages, era, and rating range — recommendations learn from these plus your watch history &amp; ratings.
              </p>
            </div>
          </div>

          <button
            type="submit"
            disabled={savingPrefs}
            className="inline-flex w-fit items-center justify-center gap-2 rounded-2xl bg-gradient-to-r from-purple-500 to-violet-600 px-5 py-2.5 text-xs font-semibold text-white shadow-md shadow-purple-700/30 transition hover:brightness-110 disabled:opacity-60"
          >
            {savingPrefs ? (
              <>
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
                Saving…
              </>
            ) : (
              <>
                <Save className="h-3.5 w-3.5" />
                Save Preferences
              </>
            )}
          </button>
        </div>

        {prefsFeedback && (
          <div
            className={`mt-4 flex items-center gap-2 rounded-xl border px-3.5 py-2.5 text-xs ${
              prefsFeedback.type === 'ok'
                ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-200'
                : 'border-rose-500/30 bg-rose-500/10 text-rose-200'
            }`}
          >
            {prefsFeedback.type === 'ok' ? (
              <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-400" />
            ) : (
              <AlertCircle className="h-4 w-4 shrink-0 text-rose-400" />
            )}
            <span>{prefsFeedback.text}</span>
          </div>
        )}

        {/* Favorite genres */}
        <div className="mt-5">
          <p className="mb-2 text-xs font-semibold uppercase tracking-[0.16em] text-zinc-400">
            Favorite Genres
          </p>
          <div className="flex flex-wrap gap-2">
            {GENRE_OPTIONS.map((genre) => {
              const active = favGenres.some((g) => g.toLowerCase() === genre.toLowerCase())
              return (
                <button
                  key={genre}
                  type="button"
                  onClick={() => setFavGenres((prev) => toggleListItem(prev, genre))}
                  className={`inline-flex items-center gap-1 rounded-full px-3 py-1 text-xs font-medium transition ${
                    active
                      ? 'bg-purple-500 text-white shadow-sm shadow-purple-700/40'
                      : 'border border-white/10 bg-[#141724] text-zinc-300 hover:border-purple-400/45 hover:text-white'
                  }`}
                >
                  {active && <Check className="h-3 w-3" />}
                  {genre}
                </button>
              )
            })}
          </div>
        </div>

        {/* Preferred languages */}
        <div className="mt-5">
          <p className="mb-2 text-xs font-semibold uppercase tracking-[0.16em] text-zinc-400">
            Preferred Languages
          </p>
          <div className="flex flex-wrap gap-2">
            {LANGUAGE_OPTIONS.map((lang) => {
              const active = prefLanguages.some((l) => l.toLowerCase() === lang.toLowerCase())
              return (
                <button
                  key={lang}
                  type="button"
                  onClick={() => setPrefLanguages((prev) => toggleListItem(prev, lang))}
                  className={`inline-flex items-center gap-1 rounded-full px-3 py-1 text-xs font-medium transition ${
                    active
                      ? 'bg-fuchsia-600 text-white shadow-sm shadow-fuchsia-800/40'
                      : 'border border-white/10 bg-[#141724] text-zinc-300 hover:border-fuchsia-400/45 hover:text-white'
                  }`}
                >
                  {active && <Check className="h-3 w-3" />}
                  {lang}
                </button>
              )
            })}
          </div>
        </div>

        {/* Preferred movie types */}
        <div className="mt-5">
          <p className="mb-2 text-xs font-semibold uppercase tracking-[0.16em] text-zinc-400">
            Preferred Movie Types
          </p>
          <div className="flex flex-wrap gap-2">
            {MOVIE_TYPE_OPTIONS.map((item) => {
              const active = prefMovieTypes.includes(item.value)
              return (
                <button
                  key={item.value}
                  type="button"
                  onClick={() =>
                    setPrefMovieTypes((prev) =>
                      prev.includes(item.value)
                        ? prev.filter((v) => v !== item.value)
                        : [...prev, item.value]
                    )
                  }
                  className={`rounded-lg px-2.5 py-1 text-[11px] font-medium transition ${
                    active
                      ? 'border border-purple-400/60 bg-purple-500/20 text-purple-100'
                      : 'border border-white/10 bg-[#141724] text-zinc-400 hover:border-white/25 hover:text-zinc-200'
                  }`}
                >
                  {item.label}
                </button>
              )
            })}
          </div>
        </div>

        {/* Era & rating range */}
        <div className="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div>
            <label
              htmlFor="pref-era"
              className="mb-1.5 block text-xs font-semibold uppercase tracking-[0.16em] text-zinc-400"
            >
              Release Period
            </label>
            <select
              id="pref-era"
              value={releasePeriod}
              onChange={(event) => setReleasePeriod(event.target.value)}
              className="w-full rounded-xl border border-white/10 bg-[#080a11] px-3 py-2 text-sm text-white focus:border-purple-500/60 focus:outline-none"
            >
              {RELEASE_PERIOD_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value} className="bg-[#0e111b]">
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label
              htmlFor="pref-min-rating"
              className="mb-1.5 block text-xs font-semibold uppercase tracking-[0.16em] text-zinc-400"
            >
              Min Rating (0–10)
            </label>
            <input
              id="pref-min-rating"
              type="number"
              min="0"
              max="10"
              step="0.1"
              value={minRating}
              onChange={(event) => setMinRating(event.target.value)}
              placeholder="e.g., 7.5"
              className="w-full rounded-xl border border-white/10 bg-[#080a11] px-3 py-2 text-sm text-white placeholder-zinc-600 focus:border-purple-500/60 focus:outline-none"
            />
          </div>

          <div>
            <label
              htmlFor="pref-max-rating"
              className="mb-1.5 block text-xs font-semibold uppercase tracking-[0.16em] text-zinc-400"
            >
              Max Rating (0–10)
            </label>
            <input
              id="pref-max-rating"
              type="number"
              min="0"
              max="10"
              step="0.1"
              value={maxRating}
              onChange={(event) => setMaxRating(event.target.value)}
              placeholder="e.g., 10.0"
              className="w-full rounded-xl border border-white/10 bg-[#080a11] px-3 py-2 text-sm text-white placeholder-zinc-600 focus:border-purple-500/60 focus:outline-none"
            />
          </div>
        </div>

        <p className="mt-4 text-[11px] text-zinc-500">
          Note: Favorite actor preferences are currently disabled because the MySQL <code className="text-zinc-400">movies</code> table does not store cast/actor columns yet.
        </p>
      </form>

      {/* 2. Quick Interaction + Watch History & Favorites */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Watch History card */}
        <div className="rounded-3xl border border-white/[0.08] bg-[#0d1019]/95 p-5 shadow-xl shadow-black/40">
          <div className="flex items-center justify-between">
            <h3 className="flex items-center gap-2 font-display text-base font-semibold text-white">
              <Eye className="h-4 w-4 text-purple-400" />
              Watch History ({watchHistory.length})
            </h3>
          </div>

          {/* Quick log from real catalog */}
          {catalog.length > 0 && (
            <div className="mt-3 flex flex-col gap-2 sm:flex-row">
              <select
                value={selectedMovieId}
                onChange={(event) => setSelectedMovieId(event.target.value)}
                aria-label="Select movie from database"
                className="flex-1 rounded-xl border border-white/10 bg-[#080a11] px-3 py-2 text-xs text-white focus:border-purple-500/60 focus:outline-none"
              >
                {catalog.map((m) => (
                  <option key={m.id} value={String(m.id)} className="bg-[#0e111b]">
                    {m.title} ({m.release_year || 'N/A'})
                  </option>
                ))}
              </select>

              <div className="flex flex-wrap gap-1.5">
                <button
                  type="button"
                  disabled={!selectedMovieId || actionBusyId !== null}
                  onClick={() => handleToggleWatched(Number(selectedMovieId))}
                  className="inline-flex items-center gap-1 rounded-xl border border-purple-500/35 bg-purple-500/15 px-3 py-2 text-xs font-medium text-purple-100 hover:bg-purple-500/25 disabled:opacity-50"
                >
                  {watchedIdSet.has(Number(selectedMovieId)) ? (
                    <>
                      <EyeOff className="h-3.5 w-3.5" /> Unwatch
                    </>
                  ) : (
                    <>
                      <Eye className="h-3.5 w-3.5" /> Mark Watched
                    </>
                  )}
                </button>

                <button
                  type="button"
                  disabled={!selectedMovieId || actionBusyId !== null}
                  onClick={() =>
                    handleFeedbackUpdate(Number(selectedMovieId), {
                      rating: Number(quickRating) || 8,
                      isFavorite: true,
                      reaction: 'like',
                    })
                  }
                  title="Save as favorite with rating"
                  className="inline-flex items-center gap-1 rounded-xl border border-pink-500/35 bg-pink-500/15 px-3 py-2 text-xs font-medium text-pink-200 hover:bg-pink-500/25 disabled:opacity-50"
                >
                  <Heart className="h-3.5 w-3.5" /> Save Fav
                </button>

                <select
                  value={quickRating}
                  onChange={(event) => setQuickRating(event.target.value)}
                  aria-label="Quick rating"
                  className="rounded-xl border border-white/10 bg-[#080a11] px-2 py-2 text-xs text-amber-300 focus:border-purple-500/60 focus:outline-none"
                >
                  {[10, 9, 8, 7, 6, 5, 4, 3, 2, 1].map((n) => (
                    <option key={n} value={String(n)} className="bg-[#0e111b]">
                      ★ {n}
                    </option>
                  ))}
                </select>
              </div>
            </div>
          )}

          {actionMessage && (
            <p className="mt-2.5 text-[11px] text-purple-300">{actionMessage}</p>
          )}

          {watchHistory.length > 0 ? (
            <ul className="mt-4 max-h-56 space-y-2 overflow-y-auto pr-1">
              {watchHistory.map((item) => (
                <li
                  key={item.id}
                  className="flex items-center justify-between gap-2 rounded-xl border border-white/[0.06] bg-[#141724] px-3 py-2 text-xs"
                >
                  <div className="min-w-0">
                    <p className="truncate font-medium text-white">{item.movie.title}</p>
                    <p className="text-[11px] text-zinc-400">
                      {item.movie.genre || 'Genre N/A'} · {item.movie.language || 'Language N/A'}
                    </p>
                  </div>
                  <button
                    type="button"
                    disabled={actionBusyId === item.movie_id}
                    onClick={() => handleToggleWatched(item.movie_id)}
                    aria-label={`Remove ${item.movie.title} from watch history`}
                    className="rounded-lg p-1.5 text-zinc-400 transition hover:bg-rose-500/15 hover:text-rose-300"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </li>
              ))}
            </ul>
          ) : (
            <p className="mt-4 rounded-xl border border-dashed border-white/10 bg-white/[0.02] px-4 py-6 text-center text-xs text-zinc-400">
              No watched movies yet. Mark movies as watched so CineHub AI won&apos;t re-recommend them.
            </p>
          )}
        </div>

        {/* Favorites & Ratings card */}
        <div className="rounded-3xl border border-white/[0.08] bg-[#0d1019]/95 p-5 shadow-xl shadow-black/40">
          <div className="flex items-center justify-between">
            <h3 className="flex items-center gap-2 font-display text-base font-semibold text-white">
              <Heart className="h-4 w-4 text-pink-400" />
              Favorites &amp; Ratings ({feedbackList.length})
            </h3>
            <span className="text-[11px] text-zinc-400">
              {favoriteItems.length} favorite{favoriteItems.length !== 1 ? 's' : ''}
            </span>
          </div>

          {feedbackList.length > 0 ? (
            <ul className="mt-4 max-h-64 space-y-2 overflow-y-auto pr-1">
              {feedbackList.map((item) => (
                <li
                  key={item.id}
                  className="flex items-center justify-between gap-2 rounded-xl border border-white/[0.06] bg-[#141724] px-3 py-2 text-xs"
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-1.5">
                      {item.is_favorite && (
                        <Heart className="h-3 w-3 shrink-0 fill-pink-400 text-pink-400" />
                      )}
                      <p className="truncate font-medium text-white">{item.movie.title}</p>
                    </div>
                    <div className="mt-0.5 flex flex-wrap items-center gap-2 text-[11px] text-zinc-400">
                      {item.rating != null && (
                        <span className="inline-flex items-center gap-0.5 text-amber-300">
                          <Star className="h-3 w-3 fill-amber-400 text-amber-400" />
                          {item.rating.toFixed(1)}/10
                        </span>
                      )}
                      {item.reaction === 'like' && (
                        <span className="text-emerald-300">Liked</span>
                      )}
                      {item.reaction === 'dislike' && (
                        <span className="text-rose-300">Disliked</span>
                      )}
                    </div>
                  </div>
                  <div className="flex items-center gap-1">
                    <button
                      type="button"
                      disabled={actionBusyId === item.movie_id}
                      onClick={() =>
                        handleFeedbackUpdate(item.movie_id, { isFavorite: !item.is_favorite })
                      }
                      aria-label="Toggle favorite"
                      className="rounded-lg p-1.5 text-zinc-400 transition hover:bg-pink-500/15 hover:text-pink-300"
                    >
                      <Heart
                        className={`h-3.5 w-3.5 ${item.is_favorite ? 'fill-pink-400 text-pink-400' : ''}`}
                      />
                    </button>
                    <button
                      type="button"
                      disabled={actionBusyId === item.movie_id}
                      onClick={() => handleRemoveFeedback(item.movie_id)}
                      aria-label={`Remove feedback for ${item.movie.title}`}
                      className="rounded-lg p-1.5 text-zinc-400 transition hover:bg-rose-500/15 hover:text-rose-300"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </li>
              ))}
            </ul>
          ) : (
            <p className="mt-4 rounded-xl border border-dashed border-white/10 bg-white/[0.02] px-4 py-6 text-center text-xs text-zinc-400">
              No favorites or ratings saved yet. Rate, like, dislike, or favorite movies to personalize your AI picks.
            </p>
          )}
        </div>
      </div>

      {/* 3. Generate / Refresh Personalized Recommendations */}
      <div className="rounded-3xl border border-purple-500/25 bg-[#0d1019]/95 p-5 shadow-2xl shadow-purple-950/25 sm:p-6">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h3 className="flex items-center gap-2 font-display text-lg font-semibold text-white">
              <Sparkles className="h-4 w-4 text-purple-400" />
              Personalized For You
            </h3>
            <p className="mt-1 text-xs text-zinc-400">
              Combines your saved profile, watch history, ratings, likes, and dislikes against real MySQL movies.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <label className="inline-flex cursor-pointer items-center gap-2 text-xs text-zinc-300">
              <input
                type="checkbox"
                checked={excludeWatched}
                onChange={(event) => setExcludeWatched(event.target.checked)}
                className="h-4 w-4 rounded border-white/20 bg-[#080a11] accent-purple-500"
              />
              Exclude watched
            </label>

            <select
              value={String(limit)}
              onChange={(event) => setLimit(Number(event.target.value))}
              aria-label="Personalized recommendations count"
              className="rounded-xl border border-white/10 bg-[#080a11] px-3 py-2 text-xs text-white focus:border-purple-500/60 focus:outline-none"
            >
              {[3, 5, 8, 10].map((n) => (
                <option key={n} value={String(n)} className="bg-[#0e111b]">
                  Top {n}
                </option>
              ))}
            </select>

            <button
              type="button"
              onClick={handleGeneratePersonalized}
              disabled={recLoading}
              className="inline-flex items-center justify-center gap-2 rounded-2xl bg-gradient-to-r from-purple-500 to-fuchsia-600 px-5 py-2.5 text-sm font-semibold text-white shadow-lg shadow-purple-700/30 transition hover:brightness-110 disabled:opacity-60"
            >
              <RefreshCw className={`h-4 w-4 ${recLoading ? 'animate-spin' : ''}`} />
              {recLoading ? 'Personalizing…' : recResult ? 'Refresh Recommendations' : 'Get Personalized Picks'}
            </button>
          </div>
        </div>

        {recError && (
          <div
            role="alert"
            className="mt-4 flex items-start gap-2.5 rounded-2xl border border-rose-500/35 bg-rose-500/10 p-3.5 text-sm text-rose-200"
          >
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-400" />
            <span>
              {recError.message}
              {recError.status ? ` (HTTP ${recError.status})` : ''}
            </span>
          </div>
        )}

        {recResult && (
          <div className="mt-6 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-white/[0.07] bg-[#121524] px-4 py-2.5 text-xs text-zinc-300">
              <div className="flex items-center gap-2">
                <Film className="h-4 w-4 text-purple-400" />
                <span>{recResult.message}</span>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                {recResult.model && (
                  <span className="inline-flex items-center gap-1 rounded-md border border-purple-500/25 bg-purple-500/10 px-2 py-0.5 text-[10px] text-purple-300">
                    <Cpu className="h-2.5 w-2.5" />
                    {recResult.model}
                  </span>
                )}
                {recResult.usage?.total_tokens != null && (
                  <span className="rounded-md bg-white/[0.05] px-2 py-0.5 text-[10px] text-zinc-400">
                    {recResult.usage.total_tokens} tokens
                  </span>
                )}
              </div>
            </div>

            {recResult.recommendations?.length > 0 ? (
              <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
                {recResult.recommendations.map((movie) => {
                  const fb = feedbackByMovieId.get(movie.id)
                  const isWatched = watchedIdSet.has(movie.id)
                  const isBusy = actionBusyId === movie.id
                  return (
                    <div key={movie.id} className="flex flex-col gap-2">
                      <MovieCard
                        movie={{ ...movie, badge: 'For You' }}
                        aiReason={movie.reason}
                        aiReasonTitle="Why this fits your taste"
                        accentVariant="purple"
                      />
                      {/* Quick interactive feedback bar */}
                      <div className="flex items-center justify-between gap-1 rounded-xl border border-white/[0.08] bg-[#111422] px-2.5 py-2 text-[11px]">
                        <button
                          type="button"
                          disabled={isBusy}
                          onClick={() => handleToggleWatched(movie.id)}
                          className={`inline-flex items-center gap-1 rounded-lg px-2 py-1 transition ${
                            isWatched
                              ? 'bg-purple-500/25 text-purple-200'
                              : 'text-zinc-400 hover:bg-white/[0.06] hover:text-white'
                          }`}
                        >
                          <Eye className="h-3.5 w-3.5" />
                          {isWatched ? 'Watched' : 'Watch'}
                        </button>

                        <div className="flex items-center gap-1">
                          <button
                            type="button"
                            disabled={isBusy}
                            onClick={() =>
                              handleFeedbackUpdate(movie.id, {
                                reaction: fb?.reaction === 'like' ? null : 'like',
                              })
                            }
                            aria-label={`Like ${movie.title}`}
                            className={`rounded-lg p-1.5 transition ${
                              fb?.reaction === 'like'
                                ? 'bg-emerald-500/20 text-emerald-300'
                                : 'text-zinc-400 hover:bg-white/[0.06] hover:text-emerald-300'
                            }`}
                          >
                            <ThumbsUp className="h-3.5 w-3.5" />
                          </button>

                          <button
                            type="button"
                            disabled={isBusy}
                            onClick={() =>
                              handleFeedbackUpdate(movie.id, {
                                reaction: fb?.reaction === 'dislike' ? null : 'dislike',
                              })
                            }
                            aria-label={`Dislike ${movie.title}`}
                            className={`rounded-lg p-1.5 transition ${
                              fb?.reaction === 'dislike'
                                ? 'bg-rose-500/20 text-rose-300'
                                : 'text-zinc-400 hover:bg-white/[0.06] hover:text-rose-300'
                            }`}
                          >
                            <ThumbsDown className="h-3.5 w-3.5" />
                          </button>

                          <button
                            type="button"
                            disabled={isBusy}
                            onClick={() =>
                              handleFeedbackUpdate(movie.id, {
                                isFavorite: !fb?.is_favorite,
                              })
                            }
                            aria-label={`Favorite ${movie.title}`}
                            className={`rounded-lg p-1.5 transition ${
                              fb?.is_favorite
                                ? 'bg-pink-500/20 text-pink-300'
                                : 'text-zinc-400 hover:bg-white/[0.06] hover:text-pink-300'
                            }`}
                          >
                            <Heart
                              className={`h-3.5 w-3.5 ${fb?.is_favorite ? 'fill-pink-400' : ''}`}
                            />
                          </button>
                        </div>
                      </div>
                    </div>
                  )
                })}
              </div>
            ) : (
              <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-purple-500/25 bg-[#0e111b]/70 px-6 py-10 text-center">
                <Database className="h-8 w-8 text-purple-400/70" />
                <p className="mt-3 text-sm text-zinc-300">{recResult.message}</p>
              </div>
            )}
          </div>
        )}
      </div>
    </section>
  )
}

export default PersonalizedRecommendations
