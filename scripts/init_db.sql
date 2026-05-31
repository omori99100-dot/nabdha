CREATE DATABASE nabdha;

CREATE TABLE sources (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    type VARCHAR(20) CHECK (type IN ('facebook_page','telegram_channel','rss','api')),
    url_or_id TEXT NOT NULL,
    last_fetched TIMESTAMP WITH TIME ZONE,
    enabled BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE raw_posts (
    id BIGSERIAL PRIMARY KEY,
    source_id INT REFERENCES sources(id),
    external_id VARCHAR(100) UNIQUE,
    content TEXT NOT NULL,
    media_urls TEXT[],
    fetched_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    processed BOOLEAN DEFAULT false
);

CREATE TABLE analysis_results (
    id BIGSERIAL PRIMARY KEY,
    raw_post_id BIGINT REFERENCES raw_posts(id),
    extracted_json JSONB,
    confidence FLOAT DEFAULT 0.0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    phone VARCHAR(20) UNIQUE NOT NULL,
    name VARCHAR(100),
    city VARCHAR(50),
    interests TEXT[],
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE subscriptions (
    id SERIAL PRIMARY KEY,
    user_id INT REFERENCES users(id) NOT NULL,
    plan VARCHAR(20) CHECK (plan IN ('silver','gold','api')) NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    active BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE alerts_sent (
    id BIGSERIAL PRIMARY KEY,
    user_id INT REFERENCES users(id) NOT NULL,
    alert_text TEXT NOT NULL,
    opportunity_id BIGINT REFERENCES analysis_results(id),
    sent_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    channel VARCHAR(10)
);

CREATE INDEX idx_raw_posts_unprocessed ON raw_posts(processed) WHERE processed = false;
CREATE INDEX idx_analysis_opportunities ON analysis_results((extracted_json->>'is_opportunity')) WHERE extracted_json->>'is-opportunity' = 'true';
CREATE INDEX idx_users_interests ON users USING GIN(interests);
CREATE INDEX idx_alerts_sent_opportunity ON alerts_sent(opportunity_id);
