import { Film, RotateCcw } from 'lucide-react'
import MovieCard from './MovieCard'
import { movieDetailPath } from '../data/movieDetails'

const imdbCollectionLinks = {
  imdb: 'https://www.imdb.com/chart/top-indian-movies/',
  kannada: 'https://www.imdb.com/list/ls544774215/',
  telugu: 'https://www.imdb.com/india/top-rated-telugu-movies/',
  tamil: 'https://www.imdb.com/india/top-rated-tamil-movies/',
  malayalam: 'https://www.imdb.com/india/top-rated-malayalam-movies/?sort=us',
}

function MovieGrid({ collections, selectedCollectionId, onCollectionChange, movies, searchQuery, selectedGenre, onGenreChange, onResetFilters, collectionLoading, collectionNotice, savedOnly = false, onOpen, onSave, isSaved }) {
  const selectedCollection = collections.find((collection) => collection.id === selectedCollectionId) || collections[0]
  const genres = ['All', ...new Set(selectedCollection.movies.map((movie) => movie.genre))]
  const isFiltered = searchQuery.trim() !== '' || selectedGenre !== 'All'

  return (
    <section id="movies" className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
      {/* Section header */}
      <div className="flex flex-col gap-5 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <div className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.2em] text-amber-400">
            <Film className="h-4 w-4" />
            Indian Cinema · Curated Collections
          </div>
          <h2 className="mt-2 font-display text-3xl font-bold tracking-tight text-white sm:text-4xl">
            {savedOnly ? 'Saved movies' : selectedCollection.label === 'IMDb Top 50' ? 'IMDb Top 50 Indian Movies' : `${selectedCollection.label} Movies`}
          </h2>
          <p className="mt-2 max-w-2xl text-sm text-zinc-400">
            {savedOnly ? 'Your saved titles on this device.' : selectedCollection.label === 'IMDb Top 50'
              ? 'Browse the IMDb Top 50 Indian Movies snapshot. Choose a language collection below to explore more regional cinema.'
              : `Explore ${selectedCollection.movies.length} ${selectedCollection.label} titles, including popular classics and modern favorites.`}
          </p>
          {!savedOnly && imdbCollectionLinks[selectedCollection.id] && (
            <a href={imdbCollectionLinks[selectedCollection.id]} target="_blank" rel="noreferrer" className="mt-2 inline-flex text-xs font-medium text-amber-300 hover:text-amber-200">
              {selectedCollection.id === 'kannada' ? 'View IMDb Kannada community list ↗' : 'View IMDb chart ↗'}
            </a>
          )}
        </div>
      </div>

      {!savedOnly && <div className="mt-8 flex flex-wrap gap-2 rounded-2xl border border-white/[0.08] bg-[#10131e] p-2">
        {collections.map((collection) => {
          const active = collection.id === selectedCollectionId
          return (
            <button key={collection.id} type="button" onClick={() => onCollectionChange(collection.id)} aria-pressed={active}
              className={`rounded-xl px-4 py-2 text-sm font-semibold transition ${active ? 'bg-amber-400 text-zinc-950' : 'text-zinc-300 hover:bg-white/[0.06] hover:text-white'}`}>
              {collection.label} <span className={active ? 'ml-1 opacity-70' : 'ml-1 text-zinc-500'}>{collection.movies.length}</span>
            </button>
          )
        })}
      </div>}

      {(collectionLoading || collectionNotice) && (
        <div className={`mt-4 rounded-xl border px-4 py-3 text-sm ${collectionNotice.includes('To load 50') ? 'border-amber-400/20 bg-amber-400/[0.06] text-amber-100' : 'border-white/[0.08] bg-white/[0.03] text-zinc-300'}`} role="status">
          {collectionLoading ? `Loading 50 ${selectedCollection.label} movies and posters…` : collectionNotice}
        </div>
      )}

      {/* Genre filter pills */}
      {!savedOnly && <div className="mt-5 flex flex-wrap gap-2">
          {genres.map((genre) => {
            const active = selectedGenre === genre
            return (
              <button
                key={genre}
                type="button"
                onClick={() => onGenreChange(genre)}
                className={`rounded-full px-3.5 py-1.5 text-xs font-medium transition ${
                  active
                    ? 'bg-amber-400 text-zinc-950 shadow-sm shadow-amber-400/30'
                    : 'border border-white/10 bg-white/[0.04] text-zinc-300 hover:border-white/25 hover:text-white'
                }`}
              >
                {genre}
              </button>
            )
          })}
      </div>}

      {/* Active filter hint */}
      {isFiltered && (
        <div className="mt-6 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-white/[0.07] bg-white/[0.03] px-4 py-2.5 text-sm text-zinc-300">
          <span>
            Showing <strong className="text-white">{movies.length}</strong>{' '}
            {movies.length === 1 ? 'movie' : 'movies'}
            {searchQuery.trim() && (
              <>
                {' '}
                matching <span className="text-amber-300">&ldquo;{searchQuery.trim()}&rdquo;</span>
              </>
            )}
            {selectedGenre !== 'All' && (
              <>
                {' '}
                in <span className="text-amber-300">{selectedGenre}</span>
              </>
            )}
          </span>
          <button
            type="button"
            onClick={onResetFilters}
            className="inline-flex items-center gap-1.5 text-xs font-medium text-amber-300 hover:text-amber-200"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            Clear filters
          </button>
        </div>
      )}

      {/* Movie cards grid */}
      {movies.length > 0 ? (
        <div className="mt-8 grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {movies.map((movie) => (
            <MovieCard key={`${movie.title}-${movie.year ?? movie.release_year}`} movie={movie} detailPath={movieDetailPath(movie)} onOpen={onOpen} onSave={onSave} saved={isSaved?.(movie)} />
          ))}
        </div>
      ) : (
        <div className="mt-10 flex flex-col items-center justify-center rounded-2xl border border-dashed border-white/15 bg-white/[0.02] px-6 py-16 text-center">
          <Film className="h-10 w-10 text-zinc-600" />
          <h3 className="mt-4 font-display text-lg font-semibold text-white">
            No movies matched your filter
          </h3>
          <p className="mt-1 text-sm text-zinc-400">
            Try a different title, genre, or clear your search query.
          </p>
          <button
            type="button"
            onClick={onResetFilters}
            className="mt-5 inline-flex items-center gap-2 rounded-full bg-amber-400 px-5 py-2 text-sm font-semibold text-zinc-950 transition hover:bg-amber-300"
          >
            <RotateCcw className="h-4 w-4" />
            Reset Filters
          </button>
        </div>
      )}
    </section>
  )
}

export default MovieGrid
