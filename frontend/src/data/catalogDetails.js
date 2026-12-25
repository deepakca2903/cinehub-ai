import { CURATED_SUMMARIES } from './movieSummaries'
import wikipediaDetails from './wikipediaMovieDetails.json'
import { SAMPLE_MOVIES } from './sampleMovies'

export function getCatalogDetails(id) {
  const movie = SAMPLE_MOVIES.find((item) => item.id === Number(id))
  if (!movie) return null
  const wiki = wikipediaDetails[id]
  return {
    ...movie,
    description: CURATED_SUMMARIES[id] || wiki?.overview || '',
    sourceUrl: CURATED_SUMMARIES[id] ? null : wiki?.sourceUrl,
  }
}
