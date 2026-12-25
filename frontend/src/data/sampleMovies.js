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

// Additional Kannada favorites, including films by Rakshit Shetty, Duniya Soori, and Upendra.
// Ratings are a display snapshot; these titles are not part of IMDb_TOP_50's chart ordering.
const KANNADA_FEATURES = [
  ['Kirik Party', 2016, 'Comedy', 'Kannada', '8.2', 'https://images.justwatch.com/poster/320343097/s718/kirik-party.jpg'],
  ['Ulidavaru Kandanthe', 2014, 'Crime', 'Kannada', '8.3', 'https://media-cache.cinematerial.com/p/500x/8ng7ldvg/ulidavaru-kandanthe-indian-movie-poster.jpg?v=1474552434'],
  ['Avane Srimannarayana', 2019, 'Adventure', 'Kannada', '7.8', 'https://resizing.flixster.com/-XZAfHZM39UwaGJIFWKAE8fS0ak%3D/v3/t/assets/p17710840_p_v7_aa.jpg'],
  ['Sapta Sagaradaache Ello: Side A', 2023, 'Romance', 'Kannada', '8.2', 'https://images.justwatch.com/poster/307466821/s718/saptha-sagaradaache-ello.jpg'],
  ['Sapta Sagaradaache Ello: Side B', 2023, 'Romance', 'Kannada', '8.0', 'https://image.tmdb.org/t/p/w500/7DIsSaRDmmyDViTwfl9RqV9zQTn.jpg'],
  ['Ricky', 2016, 'Thriller', 'Kannada', '7.1', 'https://images.moviebuff.com/329e84a6-071b-4527-90ba-36f61d07eb70?w=1000'],
  ['Duniya', 2007, 'Drama', 'Kannada', '7.7'],
  ['Jackie', 2010, 'Action', 'Kannada', '7.9', 'https://sund-images.sunnxt.com/13009/1000x1500_Jackie_13009_171090d9-77a6-4a2b-821a-d3b692dbca2b.jpg'],
  ['Kaddipudi', 2013, 'Crime', 'Kannada', '7.6', 'https://metadata-static.plex.tv/c/gracenote/cda9f0d6e763b2efc280c891275587e2.jpg'],
  ['Dodmane Hudga', 2016, 'Action', 'Kannada', '6.4', 'https://m.media-amazon.com/images/M/MV5BNjhhMzVmNjQtMWIyMS00MzRmLWE0OWEtNGE3M2FkNzg2YjlhXkEyXkFqcGc%40._V1_.jpg'],
  ['Tagaru', 2018, 'Crime', 'Kannada', '7.9', 'https://image.tmdb.org/t/p/original/mHNJStSnww5slOg7HvYKbQ3jvkX.jpg'],
  ['Popcorn Monkey Tiger', 2020, 'Crime', 'Kannada', '7.8', 'https://images.moviebuff.com/bc931afb-4a24-4860-a184-3b24a29a11fe?w=1000'],
  ['Bad Manners', 2023, 'Action', 'Kannada', '6.0', 'https://sund-images.sunnxt.com/192218/1000x1500_BadManners_192218_4b16dd58-6823-4aae-9339-cceab661568d.jpg'],
  ['Upendra', 1999, 'Thriller', 'Kannada', '8.8', 'https://image.tmdb.org/t/p/original/1ZINEcYPJp8XOlsw2emyFuKgEOb.jpg'],
  ['Om', 1995, 'Crime', 'Kannada', '8.9'],
  ['A', 1998, 'Drama', 'Kannada', '8.0', 'https://a.ltrbxd.com/resized/film-poster/1/5/0/0/0/1/150001-a-0-600-0-900-crop.jpg?v=1743b3f37a'],
  ['Super', 2010, 'Thriller', 'Kannada', '7.5', 'https://sund-images.sunnxt.com/17455/1000x1500_Super_17455_39c16430-d2ec-42cb-a450-9f53901c9059.jpg'],
  ['Uppi 2', 2015, 'Thriller', 'Kannada', '7.6', 'https://images.moviebuff.com/b7ba0d85-e4ce-4176-92c3-e755849e9e3c?w=600'],
  ['Godhi Banna Sadharana Mykattu', 2016, 'Drama', 'Kannada', '8.6', 'https://images.justwatch.com/poster/321263443/s718/godhi-banna-sadharana-mykattu.jpg'],
  ['RangiTaranga', 2015, 'Mystery', 'Kannada', '8.2', 'https://sund-images.sunnxt.com/105589/500x750_RangiTaranga_105589_0f9d134b-6f1c-49eb-ad78-0a7f0a4bc5bb.jpg'],
  ['Kantara', 2022, 'Action', 'Kannada', '8.2', 'https://m.media-amazon.com/images/M/MV5BNjQyNGI5OWEtZjI1Yy00NDVjLWE4MTAtMzRlNzU1NzM2OGVkXkEyXkFqcGdeQXVyMTA1NzEzOTU1._V1_.jpg'],
  ['Lucia', 2013, 'Thriller', 'Kannada', '8.3', 'https://images.moviebuff.com/9ee6dc4b-77ba-4cc7-8cdb-720cac668b72?w=1000'],
  ['Mungaru Male', 2006, 'Romance', 'Kannada', '8.1', 'https://assets.gqindia.com/photos/67c06b288dcf5ec39be73574/master/w_1600%2Cc_limit/Mungaru-Male1.jpg'],
  ['Gaalipata', 2008, 'Comedy', 'Kannada', '7.9'],
  ['Dia', 2020, 'Romance', 'Kannada', '8.0', 'https://images.moviebuff.com/fafe4f58-2807-4598-8cbf-ab981aae1c56?w=1000'],
  ['Bell Bottom', 2019, 'Mystery', 'Kannada', '8.1', 'https://images.moviebuff.com/ad71e9c1-ed59-4124-873c-49ccf2cd365a?w=1000'],
  ['U-Turn', 2016, 'Thriller', 'Kannada', '8.0', 'https://www.impawards.com/intl/india/2016/posters/u_turn_ver24_xlg.jpg'],
  ['Thithi', 2015, 'Drama', 'Kannada', '8.1'],
]

const TELUGU_FEATURES = [
  ['Rangasthalam', 2018, 'Drama', 'Telugu', '8.2'],
  ['Mahanati', 2018, 'Biography', 'Telugu', '8.4'],
  ['Eega', 2012, 'Fantasy', 'Telugu', '7.7'],
  ['Baahubali 2: The Conclusion', 2017, 'Action', 'Telugu', '8.2'],
  ['Arjun Reddy', 2017, 'Romance', 'Telugu', '7.9'],
  ['Pelli Choopulu', 2016, 'Romance', 'Telugu', '8.2'],
  ['Agent Sai Srinivasa Athreya', 2019, 'Mystery', 'Telugu', '8.3'],
  ['Kshanam', 2016, 'Thriller', 'Telugu', '8.2'],
  ['Mathu Vadalara', 2019, 'Comedy', 'Telugu', '8.2'],
  ['Vedam', 2010, 'Drama', 'Telugu', '8.1'],
]

const TAMIL_FEATURES = [
  ['Super Deluxe', 2019, 'Drama', 'Tamil', '8.2'],
  ['Vikram Vedha', 2017, 'Crime', 'Tamil', '8.2'],
  ['Vaaranam Aayiram', 2008, 'Romance', 'Tamil', '8.2'],
  ['Jigarthanda', 2014, 'Crime', 'Tamil', '8.2'],
  ['Kaaka Muttai', 2014, 'Comedy', 'Tamil', '8.3'],
  ['Peranbu', 2018, 'Drama', 'Tamil', '8.7'],
  ['Karnan', 2021, 'Action', 'Tamil', '8.0'],
  ['Mandela', 2021, 'Comedy', 'Tamil', '8.4'],
  ['Aruvi', 2016, 'Drama', 'Tamil', '8.4'],
  ['Paruthiveeran', 2007, 'Romance', 'Tamil', '8.2'],
]

const MALAYALAM_FEATURES = [
  ['Premam', 2015, 'Romance', 'Malayalam', '8.3'],
  ['Maheshinte Prathikaaram', 2016, 'Comedy', 'Malayalam', '8.3'],
  ['Angamaly Diaries', 2017, 'Crime', 'Malayalam', '7.9'],
  ['Ee.Ma.Yau.', 2018, 'Drama', 'Malayalam', '8.0'],
  ['Ayyappanum Koshiyum', 2020, 'Action', 'Malayalam', '8.0'],
  ['Joji', 2021, 'Crime', 'Malayalam', '7.8'],
  ['Sudani from Nigeria', 2018, 'Comedy', 'Malayalam', '8.2'],
  ['Thondimuthalum Driksakshiyum', 2017, 'Drama', 'Malayalam', '8.0'],
  ['Premalu', 2024, 'Romance', 'Malayalam', '7.9'],
  ['Manjummel Boys', 2024, 'Thriller', 'Malayalam', '8.2'],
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
    poster_url: `/posters/${idOffset + index + 1}.jpg`,
    collection,
    badge: badgePrefix === 'IMDb' ? `IMDb #${index + 1}` : badgePrefix,
    palette: PALETTES[(idOffset + index) % PALETTES.length],
    motif: ['eclipse', 'orbit', 'curtain', 'horizon', 'reel', 'moon', 'lines'][(idOffset + index) % 7],
  }),
)

export const MOVIE_COLLECTIONS = [
  { id: 'imdb', label: 'IMDb Top 50', movies: toMovies(IMDb_TOP_50, 'IMDb Top 50', 'IMDb', 0) },
  { id: 'kannada', label: 'Kannada', movies: toMovies(KANNADA_FEATURES, 'Kannada', 'Kannada Cinema', IMDb_TOP_50.length) },
  { id: 'telugu', label: 'Telugu', movies: toMovies(TELUGU_FEATURES, 'Telugu', 'Telugu Cinema', IMDb_TOP_50.length + KANNADA_FEATURES.length) },
  { id: 'tamil', label: 'Tamil', movies: toMovies(TAMIL_FEATURES, 'Tamil', 'Tamil Cinema', IMDb_TOP_50.length + KANNADA_FEATURES.length + TELUGU_FEATURES.length) },
  { id: 'malayalam', label: 'Malayalam', movies: toMovies(MALAYALAM_FEATURES, 'Malayalam', 'Malayalam Cinema', IMDb_TOP_50.length + KANNADA_FEATURES.length + TELUGU_FEATURES.length + TAMIL_FEATURES.length) },
  { id: 'english', label: 'English', movies: toMovies(ENGLISH_FEATURES, 'English', 'English Cinema', IMDb_TOP_50.length + KANNADA_FEATURES.length + TELUGU_FEATURES.length + TAMIL_FEATURES.length + MALAYALAM_FEATURES.length) },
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
