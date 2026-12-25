import { useMemo, useState } from 'react'
import HeroSection from '../components/HeroSection'
import MovieGrid from '../components/MovieGrid'
import { getBundledPoster, MOVIE_COLLECTIONS } from '../data/sampleMovies'
import { fetchLanguageMovieCollection } from '../services/api'

function HomePage() {
  const [searchQuery, setSearchQuery] = useState('')
  const [selectedGenre, setSelectedGenre] = useState('All')
  const [selectedCollectionId, setSelectedCollectionId] = useState('imdb')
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

  const handleSearchSubmit = (event) => {
    event.preventDefault()
    const moviesSection = document.getElementById('movies')
    if (moviesSection) {
      moviesSection.scrollIntoView({ behavior: 'smooth', block: 'start' })
    }
  }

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
      <HeroSection
        searchQuery={searchQuery}
        onSearchChange={setSearchQuery}
        onSearchSubmit={handleSearchSubmit}
      />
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

export default HomePage
