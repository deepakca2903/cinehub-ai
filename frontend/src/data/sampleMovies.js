import regionalTop50 from './regionalTop50.js'
import regionalMovieMetadata from './regionalMovieMetadata.json'

/**
 * Snapshot of the first 50 entries in IMDb's Top Rated Indian Movies chart.
 * Rankings and ratings can change; data is kept local for the home-page demo.
 * [title, year, genre, language, IMDb rating, poster URL]
 */
const IMDb_TOP_50 = [
  ['12th Fail', 2023, 'Drama', 'Hindi', '8.6', 'https://images.moviebuff.com/be1caf79-f984-4bdf-a23a-364985582ace?w=600'],
  ['Gol Maal', 1979, 'Comedy', 'Hindi', '8.5', 'https://m.media-amazon.com/images/M/MV5BODBjYThhYjEtYTdkMy00MjhkLTkzODYtZmJjNzA0MTRlZDZjXkEyXkFqcGc%40._V1_.jpg'],
  ['Nayakan', 1987, 'Crime', 'Tamil', '8.6', 'https://m.media-amazon.com/images/M/MV5BOTc2YThmY2EtYmI1ZC00YTk4LWE3NTUtOGNhNTAzNDMxMWFmXkEyXkFqcGc%40._V1_FMjpg_UX1000_.jpg'],
  ['Anbe Sivam', 2003, 'Comedy', 'Tamil', '8.6', 'https://m.media-amazon.com/images/M/MV5BNjVjNDkxOGYtZGY1NS00MjI2LWEyNWEtOTA1ZGQ0NjYyNmIzXkEyXkFqcGc%40._V1_.jpg'],
  ['#Home', 2021, 'Drama', 'Malayalam', '8.7', 'https://www.keralatv.in/media/2021/08/Amazon-Original-Movie-HOME.jpg'],
  ['The World of Apu', 1959, 'Drama', 'Bengali', '8.4', 'https://cdn.posteritati.com/posters/000/000/037/311/the-world-of-apu-md-web.jpg'],
  ['Sandesham', 1991, 'Comedy', 'Malayalam', '9.0', 'https://m.media-amazon.com/images/M/MV5BNWFkMzdhMzMtODJhOS00MDQ2LTkzOWItN2NjMDJlMzFiN2I5XkEyXkFqcGc%40._V1_FMjpg_UX1000_.jpg'],
  ['Manichitrathazhu', 1993, 'Horror', 'Malayalam', '8.7', 'https://images.ottplay.com/images/Manichitrathazhu_1993_movie_photo_9.jpg?height=675&impolicy=ottplay-202501_high&width=1200'],
  ['3 Idiots', 2009, 'Comedy', 'Hindi', '8.4', 'https://images.ottplay.com/posters/3_Idiots_2009_movie_poster_8.jpg'],
  ['Kireedam', 1989, 'Drama', 'Malayalam', '8.8', 'https://m.media-amazon.com/images/M/MV5BMTk1NThkN2QtNWJhOC00NTcxLWJiNjUtMzI1NzczN2FlZWIxXkEyXkFqcGc%40._V1_FMjpg_UX1000_.jpg'],
  ['Pariyerum Perumal', 2018, 'Drama', 'Tamil', '8.6', 'https://m.media-amazon.com/images/M/MV5BOTc1ZTRiYTctMGEyYi00ODVmLWFhYmQtZmNlOGFkOGEyYmIyXkEyXkFqcGc%40._V1_FMjpg_UX1000_.jpg'],
  ['777 Charlie', 2022, 'Adventure', 'Kannada', '8.6', 'https://www.paramvah.com/images/films/777-charlie/777-CharliePoster2.jpg'],
  ['C/o Kancharapalem', 2018, 'Romance', 'Telugu', '8.7', 'https://images.plex.tv/photo?scale=1&size=large-1920&url=https%3A%2F%2Fmetadata-static.plex.tv%2Ff%2Fgracenote%2Ff4b2c80dcfed24ae6371b680c1be4919.jpg'],
  ['Jersey', 2019, 'Sport', 'Telugu', '8.5', 'https://images.moviebuff.com/ba28e69b-92ec-41b1-99c8-fe7053cf6bbe?w=600'],
  ['Kumbalangi Nights', 2019, 'Drama', 'Malayalam', '8.5', 'https://m.media-amazon.com/images/M/MV5BYjYyZTNkZGYtZGJjZC00NmM2LThjNjMtMjYxYTI0NTg1NzViXkEyXkFqcGdeQXVyMzQ5Njc3NzU%40._V1_.jpg'],
  ['Black Friday', 2004, 'Crime', 'Hindi', '8.4', 'https://pbs.twimg.com/media/EDl2ZpHUcAEEsao.jpg'],
  ['Like Stars on Earth', 2007, 'Drama', 'Hindi', '8.3', 'https://m.media-amazon.com/images/M/MV5BMGI4OTE2OWUtNjdmYi00ZWRlLWE5MzctZDAxYjQ4MGI2NDc4XkEyXkFqcGc%40._V1_.jpg'],
  ['Natsamrat', 2016, 'Drama', 'Marathi', '8.8', 'https://m.media-amazon.com/images/M/MV5BMjE3ZDk1YTktYTllYy00NzMxLTg0YmMtNzFmYWUxMTBhZjFhXkEyXkFqcGc%40._V1_.jpg'],
  ['Rocketry: The Nambi Effect', 2022, 'Biography', 'Hindi', '8.6', 'https://m.media-amazon.com/images/M/MV5BNzM3NmE0YjgtMjdjMy00ZDUwLTlhZmEtY2FkZTkwNDZjMjU1XkEyXkFqcGc%40._V1_.jpg'],
  ['Meiyazhagan', 2024, 'Drama', 'Tamil', '8.5', 'https://cdn.district.in/movies-assets/images/cinema/mez-6c2dd020-6f60-11ef-8cab-43ca45a3e1e8.jpeg'],
  ['Nadodikkattu', 1987, 'Comedy', 'Malayalam', '8.8', 'https://image.tmdb.org/t/p/w500/ePuAtxBT6DDMHmk6eusFpIWi64A.jpg'],
  ['Mayabazar', 1957, 'Fantasy', 'Telugu', '9.0', 'https://image.tmdb.org/t/p/original/pJfpDHlmVgMgg0VNCufj9gIhnbU.jpg'],
  ['96', 2018, 'Romance', 'Tamil', '8.4', 'https://m.media-amazon.com/images/M/MV5BMGI5M2Q4MDktOWVlOS00MzVjLWJlNzktMWZmYTkwOGI2MDc4XkEyXkFqcGc%40._V1_FMjpg_UX1000_.jpg'],
  ['Dangal', 2016, 'Sport', 'Hindi', '8.3', 'https://m.media-amazon.com/images/M/MV5BMTQ4MzQzMzM2Nl5BMl5BanBnXkFtZTgwMTQ1NzU3MDI%40._V1_.jpg'],
  ['Drishyam 2', 2021, 'Thriller', 'Malayalam', '8.4', 'https://images-na.ssl-images-amazon.com/images/S/pv-target-images/411c097072eb219a8ec760bc4abaa3b417ef470368e159b016808a7350fbb3f9._RI_V_TTW_.jpg'],
  ['Anniyan', 2005, 'Thriller', 'Tamil', '8.4', 'https://media.senscritique.com/media/000004179112/0/anniyan.jpg'],
  ['Kaithi', 2019, 'Action', 'Tamil', '8.4', 'https://m.media-amazon.com/images/M/MV5BODQyM2EzNGQtYTlhNC00MTk4LWEzOGYtMzIyMjNlYzU0MzYxXkEyXkFqcGc%40._V1_.jpg'],
  ['Interrogation', 2015, 'Crime', 'Tamil', '8.4', 'https://images.justwatch.com/poster/267533311/s718/interrogation.%7Bformat%7D'],
  ['Thalapathi', 1991, 'Crime', 'Tamil', '8.5', 'https://m.media-amazon.com/images/M/MV5BZGNmZGEzNmUtZTY3Yy00M2NmLThiZWYtZjZiNWZkYjEwNjhhXkEyXkFqcGc%40._V1_FMjpg_UX1000_.jpg'],
  ['Soorarai Pottru', 2020, 'Drama', 'Tamil', '8.6', 'https://m.media-amazon.com/images/M/MV5BY2JkNTFhYjMtMGM0MS00NmIzLWE5ZDgtYmMxOTEwYWMzODgyXkEyXkFqcGc%40._V1_.jpg'],
  ['Sita Ramam', 2022, 'Romance', 'Telugu', '8.5', 'https://m.media-amazon.com/images/M/MV5BZTAwMjQzNzgtNGNhMC00Y2FiLWIyNzItNmNjMmM2ZDA5NmZmXkEyXkFqcGc%40._V1_.jpg'],
  ['Thevar Magan', 1992, 'Drama', 'Tamil', '8.6', 'https://image.tmdb.org/t/p/w500/wL6DTw3fNDXFnWRdZyvJWpGQaeY.jpg'],
  ['Nuvvu Naaku Nachchav', 2001, 'Comedy', 'Telugu', '8.8', 'https://m.media-amazon.com/images/M/MV5BNzIwOTNhNTctNzg1Yi00Y2Q4LThiOTQtODA2ZjhlNmFiMDM3XkEyXkFqcGc%40._V1_FMjpg_UX1000_.jpg'],
  ['Drishyam', 2013, 'Thriller', 'Malayalam', '8.4', 'https://m.media-amazon.com/images/M/MV5BODMwYjNmYjUtZTUyOC00NGM0LTg1ZWItZjhjM2MyZTI4OTlmXkEyXkFqcGc%40._V1_.jpg'],
  ['Asuran', 2019, 'Action', 'Tamil', '8.4', 'https://m.media-amazon.com/images/M/MV5BMzQ1MGFkNmQtNjE1Mi00MWJiLWE0OGEtNzk5N2NkMWY4NmVlXkEyXkFqcGc%40._V1_.jpg'],
  ['Kadaisi Vivasayi', 2021, 'Drama', 'Tamil', '8.7', 'https://image.tmdb.org/t/p/original/8TNnEojAEc8Kt6HMWgQNRPcL9J3.jpg'],
  ['Baththa', 2026, 'Comedy', 'Tamil', '8.5', 'https://poster.gsc.com.my/2026/260930_Baththa_big.jpg'],
  ['Jai Bhim', 2021, 'Drama', 'Tamil', '8.6', 'https://images.assettype.com/nationalherald/2021-10/e29d6883-52ed-48a4-ab02-a02e820bd9e9/_Jai_Bhim__hype_gets_a_boost_with__Power__song_release.jpg'],
  ['Thani Oruvan', 2015, 'Thriller', 'Tamil', '8.4', 'https://image.tmdb.org/t/p/w780/90ZpZw1qZlt0RUVByJATFVUEeEm.jpg'],
  ['Sarpatta Parambarai', 2021, 'Sport', 'Tamil', '8.4', 'https://images.moviebuff.com/00457a09-ce47-4fe2-9e37-5444bcf1c1fe?w=1000'],
  ['Lost Ladies', 2023, 'Comedy', 'Hindi', '8.3', 'https://assets.gadgets360cdn.com/pricee/assets/product/202309/Lost-Ladies_1694499161.jpg'],
  ['Maharaja', 2024, 'Thriller', 'Tamil', '8.3', 'https://cdn.district.in/movies-assets/images/cinema/164545-c46fe080-3f4e-11ef-99b5-d35223c98590.jpg?im=Resize%2Cwidth%3D720'],
  ['Vada Chennai', 2018, 'Crime', 'Tamil', '8.4', 'https://image.tmdb.org/t/p/w600_and_h900_face/4Pa7SriYtq4BdoS2BAPm6w66vLi.jpg'],
  ['Jaane Bhi Do Yaaro', 1983, 'Comedy', 'Hindi', '8.3', 'https://filmfare.wwmindia.com/content/2015/Jun/fjaanebhidoyaaro_1433160490_640x640.jpg'],
  ['Devasuram', 1993, 'Drama', 'Malayalam', '8.7', 'https://image.tmdb.org/t/p/original/cSgB64NGnl9iIWUgcmMN6k2mube.jpg'],
  ['Ratsasan', 2018, 'Thriller', 'Tamil', '8.3', 'https://images.moviebuff.com/153501f0-615b-4c4d-aa4b-2d340b1a1b68?w=1000'],
  ['Chithram', 1988, 'Comedy', 'Malayalam', '8.7', 'https://m.media-amazon.com/images/M/MV5BN2QyMjgyNDMtMTAyZS00YTU3LTlhMTYtNWVjYTE5MTdmOTgzXkEyXkFqcGc%40._V1_FMjpg_UX1000_.jpg'],
  ['Bangalore Days', 2014, 'Romance', 'Malayalam', '8.3', 'https://image.tmdb.org/t/p/w440_and_h660_face/iFMyZw1DTGvZ8hPa0eTseSFiRT1.jpg'],
  ['Aparajito', 1956, 'Drama', 'Bengali', '8.2', 'https://assets-in.bmscdn.com/iedb/movies/images/extra/vertical_logo/mobile/thumbnail/xxlarge/aparajito-et00065496-24-06-2021-01-00-52.jpg'],
  ['Khosla Ka Ghosla!', 2006, 'Comedy', 'Hindi', '8.2', 'https://www.impawards.com/intl/india/2006/posters/khosla_ka_ghosla.jpg'],
]

const ENGLISH_FEATURES = [
  ['The Shawshank Redemption', 1994, 'Drama', 'English', '9.3'],
  ['The Godfather', 1972, 'Crime', 'English', '9.2'],
  ['The Dark Knight', 2008, 'Action', 'English', '9.0'],
  ['Pulp Fiction', 1994, 'Crime', 'English', '8.9'],
  ['The Lord of the Rings: The Return of the King', 2003, 'Fantasy', 'English', '9.0'],
  ['Forrest Gump', 1994, 'Drama', 'English', '8.8'],
  ['The Matrix', 1999, 'Action', 'English', '8.7'],
  ['Interstellar', 2014, 'Science Fiction', 'English', '8.7'],
  ['Fight Club', 1999, 'Drama', 'English', '8.8'],
  ['The Silence of the Lambs', 1991, 'Thriller', 'English', '8.6'],
]

const PALETTES = [
  { from: '#25140b', via: '#5b2816', to: '#d97706', accent: '#fbbf24', glow: 'rgba(251, 191, 36, 0.35)' },
  { from: '#11251d', via: '#174b3a', to: '#16a34a', accent: '#86efac', glow: 'rgba(74, 222, 128, 0.28)' },
  { from: '#21121a', via: '#54233a', to: '#be185d', accent: '#f9a8d4', glow: 'rgba(244, 114, 182, 0.3)' },
  { from: '#181b35', via: '#323b70', to: '#4f46e5', accent: '#a5b4fc', glow: 'rgba(129, 140, 248, 0.32)' },
  { from: '#1b1e0d', via: '#4a4d17', to: '#a16207', accent: '#fde047', glow: 'rgba(250, 204, 21, 0.3)' },
  { from: '#101c25', via: '#183b4c', to: '#0369a1', accent: '#7dd3fc', glow: 'rgba(56, 189, 248, 0.28)' },
  { from: '#171329', via: '#34225a', to: '#7e22ce', accent: '#d8b4fe', glow: 'rgba(192, 132, 252, 0.3)' },
  { from: '#261317', via: '#612630', to: '#e11d48', accent: '#fda4af', glow: 'rgba(244, 63, 94, 0.3)' },
]

const toMovies = (rows, collection, badgePrefix, idOffset) => rows.map(
  ([title, year, genre, language, rating, poster_url], index) => ({
    id: idOffset + index + 1,
    title,
    year,
    genre,
    language,
    rating,
    poster_url: poster_url || `/posters/${idOffset + index + 1}.jpg`,
    collection,
    badge: badgePrefix === 'IMDb' ? `IMDb #${index + 1}` : badgePrefix,
    palette: PALETTES[(idOffset + index) % PALETTES.length],
    motif: ['eclipse', 'orbit', 'curtain', 'horizon', 'reel', 'moon', 'lines'][(idOffset + index) % 7],
  }),
)

const toRegionalMovies = (rows, language, collection, idOffset) => toMovies(
  rows.map(([title, fallbackRating], index) => {
    const metadata = regionalMovieMetadata[String(idOffset + index + 1)] || {}
    return [
      title,
      metadata.year ?? null,
      'Drama',
      language,
      String(metadata.rating ?? fallbackRating),
      metadata.posterUrl ?? null,
    ]
  }),
  collection,
  'IMDb',
  idOffset,
)

export const MOVIE_COLLECTIONS = [
  { id: 'imdb', label: 'IMDb Top 50', movies: toMovies(IMDb_TOP_50, 'IMDb Top 50', 'IMDb', 0) },
  { id: 'kannada', label: 'Kannada IMDb Top 50', movies: toRegionalMovies(regionalTop50.kannada, 'Kannada', 'Kannada IMDb Top 50', 50) },
  { id: 'telugu', label: 'Telugu IMDb Top 50', movies: toRegionalMovies(regionalTop50.telugu, 'Telugu', 'Telugu IMDb Top 50', 100) },
  { id: 'tamil', label: 'Tamil IMDb Top 50', movies: toRegionalMovies(regionalTop50.tamil, 'Tamil', 'Tamil IMDb Top 50', 150) },
  { id: 'malayalam', label: 'Malayalam IMDb Top 50', movies: toRegionalMovies(regionalTop50.malayalam, 'Malayalam', 'Malayalam IMDb Top 50', 200) },
  { id: 'english', label: 'English', movies: toMovies(ENGLISH_FEATURES, 'English', 'English Cinema', 250) },
]

export const SAMPLE_MOVIES = MOVIE_COLLECTIONS.flatMap((collection) => collection.movies)

// Keep bundled artwork available when a language collection is refreshed.
export function getBundledPoster(title, year) {
  const normalize = (value) => String(value || '').toLowerCase().replace(/[^a-z0-9]/g, '')
  return SAMPLE_MOVIES.find((movie) => normalize(movie.title) === normalize(title) && Number(movie.year) === Number(year))?.poster_url
}

export const MOVIE_GENRES = [
  'All',
  ...Array.from(new Set(SAMPLE_MOVIES.map((movie) => movie.genre))),
]
