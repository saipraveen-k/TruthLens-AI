-- Optional extras for PostgreSQL: a faster text search and two views with statistics.
-- The server creates its own tables when it starts, so start it once before you run this:
--   docker compose exec -T postgres psql -U postgres truthlens_db < database/init.sql

CREATE INDEX IF NOT EXISTS idx_articles_user_created ON articles (user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_articles_content_fts ON articles USING gin (to_tsvector('english', content));
CREATE INDEX IF NOT EXISTS idx_articles_title_fts ON articles USING gin (to_tsvector('english', title));

-- Saved checks per day
CREATE OR REPLACE VIEW article_stats AS
SELECT
    DATE_TRUNC('day', created_at) AS analysis_date,
    COUNT(*) AS total_analyses,
    AVG(credibility_score) AS avg_credibility,
    AVG(fake_probability) AS avg_fake_probability,
    COUNT(*) FILTER (WHERE credibility_score < 40) AS low_credibility_count,
    COUNT(*) FILTER (WHERE credibility_score >= 80) AS high_credibility_count
FROM articles
GROUP BY 1
ORDER BY 1 DESC;

-- Saved checks per rated site, counting its subdomains
CREATE OR REPLACE VIEW source_stats AS
SELECT
    s.domain_name,
    s.reliability_score,
    s.bias_rating,
    COUNT(a.article_id) AS analysis_count,
    AVG(a.credibility_score) AS avg_article_credibility,
    AVG(a.fake_probability) AS avg_fake_probability
FROM sources s
LEFT JOIN articles a
    ON LOWER(a.url) ~ ('^https?://([^/]*\.)?' || REPLACE(s.domain_name, '.', '\.') || '([:/?#]|$)')
GROUP BY s.source_id, s.domain_name, s.reliability_score, s.bias_rating
ORDER BY analysis_count DESC;
