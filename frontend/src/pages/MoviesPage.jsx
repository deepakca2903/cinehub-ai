import { useMemo, useState } from 'react'
import { Search } from 'lucide-react'
import { useSearchParams } from 'react-router-dom'
import MovieGrid from '../components/MovieGrid'
import { getBundledPoster, MOVIE_COLLECTIONS } from '../data/sampleMovies'
import { fetchLanguageMovieCollection } from '../services/api'

function MoviesPage() {
  const [searchParams] = useSearchParams()
  const [searchQuery, setSearchQuery] = useState(searchParams.get('q') || '')
  const [selectedGenre, setSelectedGenre] = useState('All')
  const [selectedCollectionId, setSelectedCollectionId] = useState(() => {
    const language = (searchParams.get('q') || '').trim().toLowerCase()
    return ['kannada', 'telugu', 'tamil', 'malayalam', 'english'].includes(language) ? language : 'imdb'
  })
  const [collections, setCollections] = useState(MOVIE_COLLECTIONS)
  const [collectionLoading, setCollectionLoading] = useState(false)
  const [collectionNotice, setCollectionNotice] = useState('')
  const selectedCollection = collections.find((item) => item.id === selectedCollectionId) || collections[0]

  const filteredMovies = useMemo(() => {
    const query = searchQuery.trim().toLowerCase()
    return selectedCollection.movies.filter((movie) => {
      const matchesGenre =
        selectedGenre === 'All' || movie.genre === selectedGenre
      const matchesQuery =
        !query ||
        movie.title.toLowerCase().includes(query) ||
        movie.genre.toLowerCase().includes(query) ||
        movie.language.toLowerCase().includes(query) ||
        String(movie.year).includes(query)
      return matchesGenre && matchesQuery
    })
  }, [searchQuery, selectedGenre, selectedCollection])

  const handleResetFilters = () => {
    setSearchQuery('')
    setSelectedGenre('All')
  }

  const handleCollectionChange = async (id) => {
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
      />
    </>
  )
}

export default MoviesPage
