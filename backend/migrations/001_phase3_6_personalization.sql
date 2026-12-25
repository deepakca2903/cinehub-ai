-- CineHub AI - Phase 3.6 Personalization Migration (MySQL 8+)
-- Safe & idempotent: does NOT alter or delete existing users, otp_codes, or movies tables.

CREATE TABLE IF NOT EXISTS user_preferences (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    favorite_genres JSON NOT NULL,
    preferred_languages JSON NOT NULL,
    preferred_movie_types JSON NOT NULL,
    release_period VARCHAR(32) NULL,
    min_rating FLOAT NULL,
    max_rating FLOAT NULL,
    created_at DATETIME NOT NULL,
    updated_at DATETIME NOT NULL,
    CONSTRAINT uq_user_preferences_user_id UNIQUE (user_id),
    CONSTRAINT fk_user_preferences_user FOREIGN KEY (user_id)
        REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS watch_history (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    movie_id INT NOT NULL,
    watched_at DATETIME NOT NULL,
    CONSTRAINT uq_watch_history_user_movie UNIQUE (user_id, movie_id),
    CONSTRAINT fk_watch_history_user FOREIGN KEY (user_id)
        REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_watch_history_movie FOREIGN KEY (movie_id)
        REFERENCES movies(id) ON DELETE CASCADE
);

CREATE INDEX idx_watch_history_user_id ON watch_history (user_id);
CREATE INDEX idx_watch_history_movie_id ON watch_history (movie_id);

CREATE TABLE IF NOT EXISTS user_movie_feedback (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    movie_id INT NOT NULL,
    rating FLOAT NULL,
    reaction VARCHAR(16) NULL,
    is_favorite BOOLEAN NOT NULL DEFAULT FALSE,
    created_at DATETIME NOT NULL,
    updated_at DATETIME NOT NULL,
    CONSTRAINT uq_feedback_user_movie UNIQUE (user_id, movie_id),
    CONSTRAINT fk_feedback_user FOREIGN KEY (user_id)
        REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_feedback_movie FOREIGN KEY (movie_id)
        REFERENCES movies(id) ON DELETE CASCADE
);

CREATE INDEX idx_feedback_user_id ON user_movie_feedback (user_id);
CREATE INDEX idx_feedback_movie_id ON user_movie_feedback (movie_id);
