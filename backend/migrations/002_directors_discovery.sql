-- CineHub AI - Director-Based Movie Discovery Migration (MySQL 8+)
-- Safe & idempotent: preserves all existing users, otp_codes, movies,
-- user_preferences, watch_history, and user_movie_feedback rows.

-- 1. Optional metadata columns on movies for TMDB import & TF-IDF similarity
-- Run each ALTER TABLE once if the column does not already exist.
ALTER TABLE movies ADD COLUMN original_language VARCHAR(16) NULL;
ALTER TABLE movies ADD COLUMN popularity FLOAT NULL;
ALTER TABLE movies ADD COLUMN keywords JSON NULL;

-- 2. Directors table
CREATE TABLE IF NOT EXISTS directors (
    id INT AUTO_INCREMENT PRIMARY KEY,
    tmdb_person_id INT NULL,
    name VARCHAR(255) NOT NULL,
    region VARCHAR(32) NOT NULL DEFAULT 'international',
    profile_image_url VARCHAR(500) NULL,
    biography TEXT NULL,
    known_for_department VARCHAR(100) NULL DEFAULT 'Directing',
    nationality VARCHAR(150) NULL,
    supported_languages JSON NOT NULL,
    known_genres JSON NOT NULL,
    style_profile JSON NULL,
    popularity FLOAT NULL,
    is_curated BOOLEAN NOT NULL DEFAULT FALSE,
    tmdb_synced BOOLEAN NOT NULL DEFAULT FALSE,
    last_synced_at DATETIME NULL,
    created_at DATETIME NOT NULL,
    updated_at DATETIME NOT NULL,
    CONSTRAINT uq_directors_tmdb_person_id UNIQUE (tmdb_person_id)
);

CREATE INDEX idx_directors_name ON directors (name);
CREATE INDEX idx_directors_region ON directors (region);

-- 3. Movie-to-Director many-to-many table (prevents duplicates)
CREATE TABLE IF NOT EXISTS movie_directors (
    id INT AUTO_INCREMENT PRIMARY KEY,
    movie_id INT NOT NULL,
    director_id INT NOT NULL,
    credit_job VARCHAR(64) NOT NULL DEFAULT 'Director',
    CONSTRAINT uq_movie_director_pair UNIQUE (movie_id, director_id),
    CONSTRAINT fk_movie_directors_movie FOREIGN KEY (movie_id)
        REFERENCES movies(id) ON DELETE CASCADE,
    CONSTRAINT fk_movie_directors_director FOREIGN KEY (director_id)
        REFERENCES directors(id) ON DELETE CASCADE
);

CREATE INDEX idx_movie_directors_movie_id ON movie_directors (movie_id);
CREATE INDEX idx_movie_directors_director_id ON movie_directors (director_id);

-- 4. User Favourite / Followed Directors table
CREATE TABLE IF NOT EXISTS favorite_directors (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    director_id INT NOT NULL,
    created_at DATETIME NOT NULL,
    CONSTRAINT uq_favorite_user_director UNIQUE (user_id, director_id),
    CONSTRAINT fk_fav_directors_user FOREIGN KEY (user_id)
        REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_fav_directors_director FOREIGN KEY (director_id)
        REFERENCES directors(id) ON DELETE CASCADE
);

CREATE INDEX idx_fav_directors_user_id ON favorite_directors (user_id);
CREATE INDEX idx_fav_directors_director_id ON favorite_directors (director_id);
