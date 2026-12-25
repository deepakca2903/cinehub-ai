import axios from 'axios'

/**
 * Base URL for the CineHub AI FastAPI backend.
 * Reads from frontend/.env (VITE_API_BASE_URL) with a safe local dev default.
 */
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL?.trim()
  || (import.meta.env.DEV ? 'http://127.0.0.1:8000' : '')
const API_DISPLAY_URL = API_BASE_URL || (typeof window !== 'undefined' ? window.location.origin : 'the current site')

export const TOKEN_STORAGE_KEY = 'cinehub_access_token'

/**
 * Shared Axios instance configured for the CineHub AI backend API.
 */
const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15000,
  headers: {
    Accept: 'application/json',
    'Content-Type': 'application/json',
  },
})

/**
 * Automatically attach the JWT Bearer token when present.
 */
api.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_STORAGE_KEY)
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

/**
 * Convert Axios / backend error objects into friendly messages for the UI.
 */
export function extractErrorMessage(error, fallbackMessage) {
  if (error?.response?.data?.message) {
    return error.response.data.message
  }
  if (error?.response?.status === 422) {
    return 'Please check your message. It must be between 2 and 1000 characters.'
  }
  if (error?.response?.status === 429) {
    return 'The AI assistant is temporarily rate-limited. Please wait a moment and try again.'
  }
  if (error?.response?.status >= 500) {
    return 'The server encountered an error while processing your request. Please try again.'
  }
  if (error?.code === 'ECONNABORTED') {
    return 'Request timed out. The server or AI service took too long to respond.'
  }
  if (error?.message === 'Network Error' || !error?.response) {
    return `Cannot reach the backend server at ${API_DISPLAY_URL}. Make sure the API service is running and its route is configured.`
  }
  return fallbackMessage || 'An unexpected error occurred while contacting the API.'
}

/**
 * Helper to return the structured error type emitted by the FastAPI backend.
 */
export function extractErrorType(error) {
  return error?.response?.data?.error_type || null
}

/* -------------------------------------------------------------------------- */
/* Phase 1 Health Endpoints                                                   */
/* -------------------------------------------------------------------------- */

export async function checkBackendHealth() {
  try {
    const response = await api.get('/health')
    return { ok: true, data: response.data, error: null }
  } catch (error) {
    return {
      ok: false,
      data: error?.response?.data || null,
      error: extractErrorMessage(error, 'Backend health check failed.'),
    }
  }
}

export async function checkDatabaseHealth() {
  try {
    const response = await api.get('/health/db')
    return { ok: true, data: response.data, error: null }
  } catch (error) {
    return {
      ok: false,
      data: error?.response?.data || null,
      error: extractErrorMessage(
        error,
        'Database health check failed. Verify MySQL is running.'
      ),
    }
  }
}

export async function fetchLanguageMovieCollection(language) {
  const response = await api.get(`/api/movies/collections/${language}`, {
    params: { limit: 50 },
  })
  return response.data
}

export async function fetchTmdbMovieDetails(id) {
  const response = await api.get(`/api/movies/tmdb/${id}`)
  return response.data
}

/* -------------------------------------------------------------------------- */
/* Authentication Endpoints                                                   */
/* -------------------------------------------------------------------------- */

export async function registerUser({ name, email, password }) {
  const response = await api.post('/api/auth/register', { name, email, password })
  return response.data
}

export async function verifyEmailOtp({ email, otp }) {
  const response = await api.post('/api/auth/verify-email', { email, otp })
  return response.data
}

export async function resendOtp({ email, purpose = 'email_verification' }) {
  const response = await api.post('/api/auth/resend-otp', { email, purpose })
  return response.data
}

export async function loginUser({ email, password }) {
  const response = await api.post('/api/auth/login', { email, password })
  return response.data
}

export async function requestPasswordReset({ email }) {
  const response = await api.post('/api/auth/forgot-password', { email })
  return response.data
}

export async function resetPasswordWithOtp({ email, otp, newPassword }) {
  const response = await api.post('/api/auth/reset-password', {
    email,
    otp,
    new_password: newPassword,
  })
  return response.data
}

export async function fetchCurrentUser() {
  const response = await api.get('/api/auth/me')
  return response.data
}

/* -------------------------------------------------------------------------- */
/* Phase 7 Admin Dashboard                                                    */
/* -------------------------------------------------------------------------- */

export async function fetchAdminOverview() {
  const response = await api.get('/api/admin/overview')
  return response.data
}

export async function fetchAdminCatalog({ q = '', offset = 0, limit = 20 } = {}) {
  const response = await api.get('/api/admin/catalog', { params: { q, offset, limit } })
  return response.data
}

export async function setAdminMovieAvailability(movieId, isAvailable) {
  const response = await api.patch(`/api/admin/catalog/${movieId}/availability`, {
    is_available: isAvailable,
  })
  return response.data
}

/* -------------------------------------------------------------------------- */
/* Groq AI Assistant Endpoints (Phase 3.1 / 3.2)                              */
/* -------------------------------------------------------------------------- */

/**
 * Send a movie-related question to POST /api/ai/chat.
 * Matches backend AIChatRequest ({ message }) and AIChatResponse ({ status, reply, model, usage }).
 */
export async function sendAIChatMessage({ message }) {
  const response = await api.post(
    '/api/ai/chat',
    { message },
    { timeout: 35000 }
  )
  return response.data
}

/**
 * Request natural-language mood detection from POST /api/ai/detect-mood.
 * Requires an active Bearer JWT token.
 */
export async function detectMoodFromText({ moodText }) {
  const response = await api.post(
    '/api/ai/detect-mood',
    { mood_text: moodText },
    { timeout: 35000 }
  )
  return response.data
}

/**
 * Request personalized, DB-grounded movie recommendations from POST /api/ai/recommendations.
 * Requires an active Bearer JWT token (attached automatically by the Axios interceptor).
 */
export async function fetchMovieRecommendations({
  mood,
  moodText = null,
  genre,
  language,
  limit,
}) {
  const payload = {
    mood: mood && mood !== 'any' ? mood : null,
    mood_text: moodText ? moodText.trim() : null,
    genre: genre && genre !== 'any' ? genre : null,
    language: language && language !== 'any' ? language : null,
    limit: Number(limit) || 5,
  }
  const response = await api.post('/api/ai/recommendations', payload, {
    timeout: 35000,
  })
  return response.data
}

/**
 * Search MySQL movies using natural-language English queries via POST /api/ai/natural-search.
 * Requires an active Bearer JWT token.
 */
export async function runNaturalMovieSearch({ query, limit = 10 }) {
  const response = await api.post(
    '/api/ai/natural-search',
    { query: query.trim(), limit: Number(limit) || 10 },
    { timeout: 35000 }
  )
  return response.data
}

/* -------------------------------------------------------------------------- */
/* Phase 3.6 Personalization, Watch History & Feedback Endpoints              */
/* -------------------------------------------------------------------------- */

export async function fetchAvailableMovies() {
  const response = await api.get('/api/movies')
  return response.data
}

/* Phase 4 Ticket Booking */
export async function fetchTheaters() {
  const response = await api.get('/api/theaters')
  return response.data
}

export async function fetchShowtimes({ movieId, theaterId } = {}) {
  const response = await api.get('/api/showtimes', {
    params: { movie_id: movieId || undefined, theater_id: theaterId || undefined },
  })
  return response.data
}

export async function fetchShowtimeSeats(showtimeId) {
  const response = await api.get(`/api/showtimes/${showtimeId}/seats`)
  return response.data
}

export async function createTicketBooking({ showtimeId, seatIds }) {
  const response = await api.post('/api/bookings', {
    showtime_id: showtimeId,
    seat_ids: seatIds,
  })
  return response.data
}

export async function fetchMyBookings() {
  const response = await api.get('/api/bookings/mine')
  return response.data
}

/* Phase 5 AI review analysis */
export async function fetchMovieReviews(movieId) {
  const response = await api.get(`/api/movies/${movieId}/reviews`)
  return response.data
}

export async function submitMovieReview(movieId, reviewText) {
  const response = await api.post(`/api/movies/${movieId}/reviews`, {
    review_text: reviewText,
  })
  return response.data
}

export async function fetchUserPreferences() {
  const response = await api.get('/api/profile/preferences')
  return response.data
}

export async function saveUserPreferences(payload) {
  const response = await api.put('/api/profile/preferences', payload)
  return response.data
}

export async function fetchWatchHistory() {
  const response = await api.get('/api/profile/watch-history')
  return response.data
}

export async function markMovieAsWatched(movieId) {
  const response = await api.post(`/api/profile/watch-history/${movieId}`)
  return response.data
}

export async function removeMovieFromHistory(movieId) {
  const response = await api.delete(`/api/profile/watch-history/${movieId}`)
  return response.data
}

export async function fetchUserFeedback() {
  const response = await api.get('/api/profile/feedback')
  return response.data
}

export async function saveMovieFeedback(movieId, { rating = null, reaction = null, isFavorite = false }) {
  const response = await api.put(`/api/profile/feedback/${movieId}`, {
    rating: rating === '' || rating === null ? null : Number(rating),
    reaction: reaction || null,
    is_favorite: Boolean(isFavorite),
  })
  return response.data
}

export async function deleteMovieFeedback(movieId) {
  const response = await api.delete(`/api/profile/feedback/${movieId}`)
  return response.data
}

export async function fetchPersonalizedRecommendations({ limit = 5, excludeWatched = true } = {}) {
  const response = await api.post(
    '/api/ai/personalized-recommendations',
    { limit: Number(limit) || 5, exclude_watched: Boolean(excludeWatched) },
    { timeout: 35000 }
  )
  return response.data
}

/* -------------------------------------------------------------------------- */
/* Director-Based Movie Discovery & Similar Style Engine                      */
/* -------------------------------------------------------------------------- */

export async function fetchDirectors({
  region = null,
  language = null,
  popular = false,
  favoritesOnly = false,
} = {}) {
  const params = {}
  if (region && region !== 'all') params.region = region
  if (language && language !== 'any') params.language = language
  if (popular) params.popular = true
  if (favoritesOnly) params.favorites_only = true
  const response = await api.get('/api/directors', { params })
  return response.data
}

export async function searchDirectorsApi(query, includeTmdb = true) {
  const response = await api.get('/api/directors/search', {
    params: { q: query, include_tmdb: includeTmdb },
  })
  return response.data
}

export async function fetchDirectorDetail(directorId) {
  const response = await api.get(`/api/directors/${directorId}`)
  return response.data
}

export async function fetchDirectorMovies(directorId, options = {}) {
  const params = {}
  if (options.language && options.language !== 'any') params.language = options.language
  if (options.genre && options.genre !== 'any') params.genre = options.genre
  if (options.releasePeriod && options.releasePeriod !== 'any') params.release_period = options.releasePeriod
  if (options.minRating !== undefined && options.minRating !== '' && options.minRating !== null) {
    params.min_rating = Number(options.minRating)
  }
  if (options.sortBy) params.sort_by = options.sortBy
  if (options.sortOrder) params.sort_order = options.sortOrder
  if (options.includeTmdb) params.include_tmdb = true
  const response = await api.get(`/api/directors/${directorId}/movies`, { params })
  return response.data
}

export async function fetchSimilarStyleMovies(directorId, limit = 8) {
  const response = await api.get(`/api/directors/${directorId}/similar`, {
    params: { limit },
  })
  return response.data
}

export async function syncDirectorFromTmdb(directorId, maxMovies = 30) {
  const response = await api.post(
    `/api/directors/${directorId}/sync-tmdb`,
    null,
    { params: { max_movies: maxMovies }, timeout: 35000 }
  )
  return response.data
}

export async function importDirectorFromTmdb(tmdbPersonId, region = 'international') {
  const response = await api.post(
    `/api/directors/import-tmdb/${tmdbPersonId}`,
    null,
    { params: { region }, timeout: 35000 }
  )
  return response.data
}

export async function fetchFavoriteDirectors() {
  const response = await api.get('/api/users/me/favorite-directors')
  return response.data
}

export async function followDirectorApi(directorId) {
  const response = await api.post('/api/users/me/favorite-directors', {
    director_id: Number(directorId),
  })
  return response.data
}

export async function unfollowDirectorApi(directorId) {
  const response = await api.delete(`/api/users/me/favorite-directors/${directorId}`)
  return response.data
}

export { API_BASE_URL }
export default api
