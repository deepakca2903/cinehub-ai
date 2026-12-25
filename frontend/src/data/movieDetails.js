import { SAMPLE_MOVIES } from './sampleMovies'

export function movieDetailPath(movie) {
  const bundled = SAMPLE_MOVIES.some((item) => item.id === movie.id && item.title === movie.title && item.year === (movie.year ?? movie.release_year))
  return `/movies/${movie.source === 'tmdb' || !bundled ? 'tmdb' : 'catalog'}-${movie.id}`
}
