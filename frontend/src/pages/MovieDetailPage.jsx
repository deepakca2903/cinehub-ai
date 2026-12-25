import { useEffect, useState } from 'react'
import { ArrowLeft, Clock, Film, Globe, Heart, Star } from 'lucide-react'
import { Link, useParams } from 'react-router-dom'
import { movieDetailPath } from '../data/movieDetails'
import { getCatalogDetails } from '../data/catalogDetails'
import { MOVIE_COLLECTIONS } from '../data/sampleMovies'
import { fetchTmdbMovieDetails } from '../services/api'

const sameMovie = (a, b) => a.title === b.title && (a.year ?? a.release_year) === (b.year ?? b.release_year)

function MovieDetailPage() {
  const { movieKey = '' } = useParams()
  const catalogMatch = /^catalog-(\d+)$/.exec(movieKey)
  const tmdbMatch = /^tmdb-(\d+)$/.exec(movieKey)
  const tmdbId = tmdbMatch?.[1] || null
  const catalogMovie = catalogMatch ? getCatalogDetails(catalogMatch[1]) : null
  const [remote, setRemote] = useState({ key: '', movie: null, error: '' })
  const [saved, setSaved] = useState(() => {
    try {
      const stored = JSON.parse(localStorage.getItem('cinehub-saved-movies') || '[]')
      return Array.isArray(stored) ? stored : []
    } catch {
      return []
    }
  })

  useEffect(() => {
    window.scrollTo(0, 0)
  }, [movieKey])

  useEffect(() => {
    if (!tmdbId) return
    let cancelled = false
    fetchTmdbMovieDetails(tmdbId).then((movie) => {
      if (!cancelled) setRemote({ key: movieKey, movie, error: '' })
    }).catch(() => {
      if (!cancelled) setRemote({ key: movieKey, movie: null, error: 'Movie details are currently unavailable. Please try again later.' })
    })
    return () => { cancelled = true }
  }, [movieKey, tmdbId])

  const movie = catalogMovie || (tmdbMatch && remote.key === movieKey ? remote.movie : null)
  const error = tmdbMatch ? (remote.key === movieKey ? remote.error : '') : catalogMovie ? '' : 'Movie not found.'
  const isSaved = movie && saved.some((item) => sameMovie(item, movie))
  const toggleSaved = () => {
    const next = isSaved ? saved.filter((item) => !sameMovie(item, movie)) : [...saved, movie]
    setSaved(next)
    try { localStorage.setItem('cinehub-saved-movies', JSON.stringify(next)) } catch { /* Storage may be unavailable. */ }
  }
  const collection = catalogMovie && MOVIE_COLLECTIONS.find((item) => item.id === catalogMovie.collection?.toLowerCase() || item.movies.some((entry) => entry.id === catalogMovie.id))
  const related = collection?.movies.filter((item) => item.id !== catalogMovie.id && item.genre === catalogMovie.genre).slice(0, 4) || []

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <Link to="/movies" className="inline-flex items-center gap-2 text-sm font-semibold text-amber-300 hover:text-amber-200"><ArrowLeft className="h-4 w-4" /> Back to movies</Link>
      {!movie ? (
        <p role="status" className="mt-8 text-zinc-300">{error || 'Loading movie details…'}</p>
      ) : (
        <>
          <section className="relative mt-6 overflow-hidden rounded-3xl border border-white/10 bg-[#10131e]">
            <div aria-hidden="true" className="absolute inset-0 overflow-hidden">
              <div className="absolute inset-0 scale-110 bg-cover bg-center opacity-20 blur-2xl" style={{ backgroundImage: movie.poster_url ? `url(${movie.poster_url})` : undefined }} />
              <div className="absolute inset-0 bg-gradient-to-r from-[#10131e] via-[#10131e]/90 to-[#10131e]/45" />
            </div>
            <div className="relative grid gap-7 p-5 sm:p-8 md:grid-cols-[240px_1fr] lg:grid-cols-[300px_1fr] lg:gap-10">
              {movie.poster_url && <img src={movie.poster_url} alt={`${movie.title} poster`} className="mx-auto aspect-[2/3] w-full max-w-[260px] rounded-2xl border border-white/15 object-cover shadow-2xl md:max-w-none" />}
              <div className="self-center">
                <p className="text-xs font-semibold uppercase tracking-[0.2em] text-amber-400">Movie details</p>
                <h1 className="mt-3 font-display text-4xl font-extrabold tracking-tight text-white sm:text-5xl">{movie.title}</h1>
                <div className="mt-5 flex flex-wrap gap-2 text-sm text-zinc-200">
                  {movie.rating != null && <span className="inline-flex items-center gap-1 rounded-full bg-amber-400/15 px-3 py-1.5 text-amber-300"><Star className="h-4 w-4 fill-amber-400" /> {Number(movie.rating).toFixed(1)}</span>}
                  {[movie.year ?? movie.release_year, movie.genre].filter(Boolean).map((value) => <span key={value} className="rounded-full border border-white/15 px-3 py-1.5">{value}</span>)}
                  {movie.language && <span className="inline-flex items-center gap-1 rounded-full border border-white/15 px-3 py-1.5"><Globe className="h-4 w-4" /> {movie.language}</span>}
                  {movie.duration_minutes > 0 && <span className="inline-flex items-center gap-1 rounded-full border border-white/15 px-3 py-1.5"><Clock className="h-4 w-4" /> {movie.duration_minutes} min</span>}
                </div>
                <button type="button" onClick={toggleSaved} aria-pressed={Boolean(isSaved)} className="mt-6 inline-flex items-center gap-2 rounded-xl bg-amber-400 px-5 py-3 font-semibold text-zinc-950 hover:bg-amber-300"><Heart className={`h-4 w-4 ${isSaved ? 'fill-current' : ''}`} /> {isSaved ? 'Saved to movies' : 'Save movie'}</button>
              </div>
            </div>
          </section>
          <section className="mt-8 rounded-2xl border border-white/10 bg-[#10131e] p-6">
            <h2 className="font-display text-2xl font-bold text-white">About the movie</h2>
            <p className="mt-3 max-w-4xl leading-relaxed text-zinc-300">{movie.description || 'A synopsis is currently unavailable for this title.'}</p>
            {movie.sourceUrl && <p className="mt-3 text-xs text-zinc-400">Excerpt from <a className="text-amber-300 underline" href={movie.sourceUrl} target="_blank" rel="noreferrer">Wikipedia</a> · <a className="underline" href="https://creativecommons.org/licenses/by-sa/4.0/" target="_blank" rel="noreferrer">CC BY-SA 4.0</a></p>}
            {movie.directors?.length > 0 && <p className="mt-4 text-sm text-zinc-300"><strong className="text-white">Director</strong> · {movie.directors.join(', ')}</p>}
            {movie.cast?.length > 0 && <p className="mt-2 text-sm text-zinc-300"><strong className="text-white">Cast</strong> · {movie.cast.join(', ')}</p>}
          </section>
          {related.length > 0 && <section className="mt-10">
            <h2 className="inline-flex items-center gap-2 font-display text-2xl font-bold text-white"><Film className="h-5 w-5 text-amber-400" /> More in {movie.genre}</h2>
            <div className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-4">
              {related.map((item) => <Link key={item.id} to={movieDetailPath(item)} className="group">
                <img src={item.poster_url} alt="" className="aspect-[2/3] w-full rounded-xl object-cover transition group-hover:opacity-80" />
                <p className="mt-2 font-semibold text-white">{item.title}</p>
                <p className="text-xs text-zinc-400">{item.year}</p>
              </Link>)}
            </div>
          </section>}
        </>
      )}
    </div>
  )
}

export default MovieDetailPage
