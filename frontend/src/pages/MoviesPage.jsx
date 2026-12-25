import { useEffect, useMemo, useState } from 'react'
import { ArrowDownUp, Heart, Search } from 'lucide-react'
import { useSearchParams } from 'react-router-dom'
import MovieGrid from '../components/MovieGrid'
import MovieDetailsDialog from '../components/MovieDetailsDialog'
import { getBundledPoster, MOVIE_COLLECTIONS } from '../data/sampleMovies'
import { fetchLanguageMovieCollection } from '../services/api'

const movieKey = (movie) => `${movie.title}|${movie.year ?? movie.release_year ?? ''}`

function MoviesPage() {
  const [searchParams] = useSearchParams()
  const [searchQuery, setSearchQuery] = useState(searchParams.get('q') || '')
  const [selectedGenre, setSelectedGenre] = useState('All')
  const [selectedCollectionId, setSelectedCollectionId] = useState(() => {
    const query = (searchParams.get('q') || '').trim().toLowerCase()
    if (['kannada', 'telugu', 'tamil', 'malayalam', 'english'].includes(query)) return query
    return MOVIE_COLLECTIONS.find((collection) => collection.movies.some((movie) => movie.title.toLowerCase() === query))?.id || 'imdb'
  })
  const [sort, setSort] = useState('curated')
  const [savedOnly, setSavedOnly] = useState(false)
  const [activeMovie, setActiveMovie] = useState(null)
  const [savedMovies, setSavedMovies] = useState(() => {
    try {
      const stored = JSON.parse(localStorage.getItem('cinehub-saved-movies') || '[]')
      return Array.isArray(stored) ? stored.filter((movie) => movie?.title) : []
    } catch { return [] }
  })
  useEffect(() => {
    try { localStorage.setItem('cinehub-saved-movies', JSON.stringify(savedMovies)) } catch { /* Storage may be unavailable. */ }
  }, [savedMovies])
  const isSaved = (movie) => savedMovies.some((item) => movieKey(item) === movieKey(movie))
  const toggleSaved = (movie) => setSavedMovies((current) => current.some((item) => movieKey(item) === movieKey(movie))
    ? current.filter((item) => movieKey(item) !== movieKey(movie))
    : [...current, movie])
  const [collections, setCollections] = useState(MOVIE_COLLECTIONS)
  const [collectionLoading, setCollectionLoading] = useState(false)
  const [collectionNotice, setCollectionNotice] = useState('')
  const selectedCollection = collections.find((item) => item.id === selectedCollectionId) || collections[0]

  const filteredMovies = useMemo(() => {
    const query = searchQuery.trim().toLowerCase()
    const results = (savedOnly ? savedMovies : selectedCollection.movies).filter((movie) => {
      const matchesGenre =
        selectedGenre === 'All' || movie.genre === selectedGenre
      const matchesQuery =
        !query ||
        movie.title.toLowerCase().includes(query) ||
        String(movie.genre || '').toLowerCase().includes(query) ||
        String(movie.language || '').toLowerCase().includes(query) ||
        String(movie.year ?? movie.release_year ?? '').includes(query)
      return matchesGenre && matchesQuery
    })
    if (sort === 'rating') results.sort((a, b) => Number(b.rating || 0) - Number(a.rating || 0))
    if (sort === 'year') results.sort((a, b) => Number(b.year ?? b.release_year ?? 0) - Number(a.year ?? a.release_year ?? 0))
    if (sort === 'title') results.sort((a, b) => a.title.localeCompare(b.title))
    return results
  }, [searchQuery, selectedGenre, selectedCollection, savedOnly, savedMovies, sort])

  const handleResetFilters = () => {
    setSearchQuery('')
    setSelectedGenre('All')
  }

  const handleCollectionChange = async (id) => {
    setSavedOnly(false)
    setSelectedCollectionId(id)
    setSelectedGenre('All')
    setCollectionNotice('')
    const target = collections.find((item) => item.id === id)
    if (!target || id === 'imdb' || target.movies.length >= 50) return

    setCollectionLoading(true)
    try {
      const result = await fetchLanguageMovieCollection(id === 'kannada' ? 'kn' : id === 'telugu' ? 'te' : id === 'tamil' ? 'ta' : id === 'malayalam' ? 'ml' : 'en')
      const movies = result.movies.map((movie, index) => ({
        ...movie,
        poster_url: getBundledPoster(movie.title, movie.year ?? movie.release_year) || movie.poster_url,
        collection: target.label,
        badge: `${target.label} Pick`,
        palette: target.movies[index % target.movies.length]?.palette,
        motif: target.movies[index % target.movies.length]?.motif,
      }))
      setCollections((current) => current.map((item) => item.id === id ? { ...item, movies } : item))
      setCollectionNotice(`Loaded ${movies.length} poster-backed ${target.label} movies from TMDB.`)
    } catch (error) {
      const detail = error?.response?.data?.detail
      setCollectionNotice(detail?.includes('TMDB_API_KEY')
        ? 'To load 50 movies with posters in every language, add TMDB_API_KEY to backend/.env and restart FastAPI. The current curated titles stay available below.'
        : detail || 'Could not load the full collection from TMDB. The current curated titles stay available below.')
    } finally {
      setCollectionLoading(false)
    }
  }

  return (
    <>
      <section className="border-b border-white/10 bg-gradient-to-br from-[#241629] to-[#07080d]">
        <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-amber-400">CineHub Catalog</p>
          <h1 className="mt-3 font-display text-4xl font-bold text-white">Movies</h1>
          <p className="mt-2 text-zinc-400">Explore movie collections across languages and genres.</p>
          <div role="search" className="relative mt-6 max-w-xl">
            <Search className="pointer-events-none absolute left-4 top-1/2 h-5 w-5 -translate-y-1/2 text-zinc-400" />
            <input
              type="search"
              aria-label="Search movies"
              placeholder="Search by title, genre, language, or year…"
              value={searchQuery}
              onChange={(event) => setSearchQuery(event.target.value)}
              className="w-full rounded-xl border border-white/15 bg-[#10131e] py-3 pl-12 pr-4 text-white placeholder:text-zinc-500 focus:border-amber-400 focus:outline-none"
            />
          </div>
        </div>
      </section>
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 pt-6 sm:px-6 lg:px-8">
        <button type="button" onClick={() => { setSavedOnly((value) => !value); setSelectedGenre('All'); setSearchQuery('') }} aria-pressed={savedOnly}
          className={`inline-flex items-center gap-2 rounded-xl border px-4 py-2.5 text-sm font-semibold ${savedOnly ? 'border-rose-400/50 bg-rose-400/10 text-rose-300' : 'border-white/15 text-zinc-200 hover:bg-white/5'}`}>
          <Heart className={`h-4 w-4 ${savedOnly ? 'fill-current' : ''}`} /> Saved movies ({savedMovies.length})
        </button>
        <label className="inline-flex items-center gap-2 text-sm text-zinc-300">
          <ArrowDownUp className="h-4 w-4 text-amber-400" /> Sort
          <select value={sort} onChange={(event) => setSort(event.target.value)} className="rounded-xl border border-white/15 bg-[#10131e] px-3 py-2.5 text-white">
            <option value="curated">Curated order</option>
            <option value="rating">Highest rated</option>
            <option value="year">Newest first</option>
            <option value="title">Title A–Z</option>
          </select>
        </label>
      </div>
      <MovieGrid
        collections={collections}
        selectedCollectionId={selectedCollectionId}
        onCollectionChange={handleCollectionChange}
        movies={filteredMovies}
        searchQuery={searchQuery}
        selectedGenre={selectedGenre}
        onGenreChange={setSelectedGenre}
        onResetFilters={handleResetFilters}
        collectionLoading={collectionLoading}
        collectionNotice={collectionNotice}
        savedOnly={savedOnly}
        onOpen={setActiveMovie}
        onSave={toggleSaved}
        isSaved={isSaved}
      />
      {activeMovie && <MovieDetailsDialog movie={activeMovie} saved={isSaved(activeMovie)} onSave={toggleSaved} onClose={() => setActiveMovie(null)} />}
    </>
  )
}

export default MoviesPage
