-- Granthakosha catalog schema (SQLite 3.50+)
-- Mirrors the master plan data model: works, editions, persons, lineage_edges,
-- versions, passages, topics, topic_edges, topic_mentions, sources, harvest_log + FTS5.

PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;

CREATE TABLE IF NOT EXISTS works (
  id TEXT PRIMARY KEY,
  title_sa TEXT,
  title_translit TEXT,
  title_en TEXT,
  aliases TEXT,                 -- JSON array
  category TEXT,
  subcategory TEXT,
  tradition TEXT,               -- JSON array
  language TEXT,
  script TEXT,
  period_traditional TEXT,
  period_scholarly TEXT,
  author_id TEXT,
  parent_work_id TEXT,          -- commentary on / part of another work
  part_of_work_id TEXT,
  description TEXT,
  status TEXT NOT NULL DEFAULT 'provisional',  -- canonical | provisional
  created_at TEXT,
  updated_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_works_category ON works(category);
CREATE INDEX IF NOT EXISTS idx_works_status ON works(status);
CREATE INDEX IF NOT EXISTS idx_works_author ON works(author_id);
CREATE INDEX IF NOT EXISTS idx_works_parent ON works(parent_work_id);

CREATE TABLE IF NOT EXISTS editions (
  id TEXT PRIMARY KEY,
  work_id TEXT,
  title TEXT,
  type TEXT,                    -- original | commentary | translation | transliteration | study | compilation | periodical | unknown
  author_id TEXT,
  editor TEXT,
  publisher TEXT,
  place TEXT,
  year TEXT,
  language TEXT,
  script TEXT,
  pages INTEGER,
  source TEXT,
  source_item_id TEXT,
  source_url TEXT,
  download_url TEXT,
  text_url TEXT,
  file_sha256 TEXT,
  file_size INTEGER,
  license TEXT,
  rights TEXT,
  quality TEXT DEFAULT 'unknown',  -- ok | broken | truncated | partial | low_ocr | unverified | unknown
  quality_notes TEXT,
  duplicate_of TEXT,
  harvested_at TEXT,
  metadata_json TEXT            -- raw source metadata (provenance)
);
CREATE INDEX IF NOT EXISTS idx_editions_work ON editions(work_id);
CREATE INDEX IF NOT EXISTS idx_editions_dup ON editions(duplicate_of);
CREATE INDEX IF NOT EXISTS idx_editions_source ON editions(source);
CREATE INDEX IF NOT EXISTS idx_editions_quality ON editions(quality);
CREATE INDEX IF NOT EXISTS idx_editions_year ON editions(year);

CREATE TABLE IF NOT EXISTS persons (
  id TEXT PRIMARY KEY,
  name TEXT,
  aliases TEXT,                 -- JSON array
  roles TEXT,                   -- JSON array: author, commentator, translator, editor, publisher, guru, shishya
  dates TEXT,
  tradition TEXT,
  bio TEXT,
  guru_ids TEXT,                -- JSON array
  shishya_ids TEXT,             -- JSON array
  source_url TEXT
);

CREATE TABLE IF NOT EXISTS lineage_edges (
  id TEXT PRIMARY KEY,
  from_type TEXT,               -- person | work
  from_id TEXT,
  to_type TEXT,
  to_id TEXT,
  relation TEXT,                -- guru_of | shishya_of | commentary_on | translation_of | quotes | cites | part_of | authored_by | commented_by | translated_by | revised_by
  evidence_edition_id TEXT,
  evidence_quote TEXT,
  source_url TEXT,
  confidence TEXT               -- high | medium | low
);
CREATE INDEX IF NOT EXISTS idx_lineage_from ON lineage_edges(from_type, from_id);
CREATE INDEX IF NOT EXISTS idx_lineage_to ON lineage_edges(to_type, to_id);

CREATE TABLE IF NOT EXISTS versions (
  id TEXT PRIMARY KEY,
  work_id TEXT,
  edition_id TEXT,
  seq INTEGER,
  date_label TEXT,
  date_start TEXT,
  date_end TEXT,
  event TEXT,                   -- composed | revised | commented | translated | printed | scanned | digitized
  actor_id TEXT,
  notes TEXT,
  source_url TEXT
);
CREATE INDEX IF NOT EXISTS idx_versions_work ON versions(work_id, seq);

CREATE TABLE IF NOT EXISTS passages (
  id TEXT PRIMARY KEY,
  edition_id TEXT,
  work_id TEXT,
  location TEXT,                -- e.g. '2.47', 'p. 123'
  text TEXT,
  lang TEXT,
  translation TEXT,
  translation_lang TEXT,
  source_url TEXT               -- deep link to scan page / e-text
);
CREATE INDEX IF NOT EXISTS idx_passages_edition ON passages(edition_id);
CREATE INDEX IF NOT EXISTS idx_passages_work ON passages(work_id);

CREATE TABLE IF NOT EXISTS topics (
  id TEXT PRIMARY KEY,
  name TEXT,
  name_sa TEXT,
  aliases TEXT,                 -- JSON array: Devanagari, IAST, English, regional spellings
  type TEXT,                    -- concept | deity | person | place | text | ritual | mantra | herb | festival | school | term | other
  description TEXT,
  parent_topic_id TEXT,
  source_url TEXT,
  status TEXT NOT NULL DEFAULT 'provisional'   -- canonical | provisional
);
CREATE INDEX IF NOT EXISTS idx_topics_type ON topics(type);
CREATE INDEX IF NOT EXISTS idx_topics_parent ON topics(parent_topic_id);

CREATE TABLE IF NOT EXISTS topic_edges (
  id TEXT PRIMARY KEY,
  from_topic_id TEXT,
  to_topic_id TEXT,
  relation TEXT,                -- broader | narrower | related | synonym | part_of
  confidence TEXT
);
CREATE INDEX IF NOT EXISTS idx_topic_edges_from ON topic_edges(from_topic_id);
CREATE INDEX IF NOT EXISTS idx_topic_edges_to ON topic_edges(to_topic_id);

-- Topics are book-level subject tags (updated 2026-12-24): work_topics for grouped
-- works, edition_topics for items not yet grouped. (topic_mentions is legacy passage-level
-- and is no longer populated or exported.)
CREATE TABLE IF NOT EXISTS work_topics (
  id TEXT PRIMARY KEY,
  work_id TEXT,
  topic_id TEXT,
  confidence TEXT,
  method TEXT,                  -- seed | extracted | curated
  evidence TEXT
);
CREATE INDEX IF NOT EXISTS idx_work_topics_work ON work_topics(work_id);
CREATE INDEX IF NOT EXISTS idx_work_topics_topic ON work_topics(topic_id);

CREATE TABLE IF NOT EXISTS edition_topics (
  id TEXT PRIMARY KEY,
  edition_id TEXT,
  topic_id TEXT,
  confidence TEXT,
  method TEXT,
  evidence TEXT
);
CREATE INDEX IF NOT EXISTS idx_edition_topics_edition ON edition_topics(edition_id);
CREATE INDEX IF NOT EXISTS idx_edition_topics_topic ON edition_topics(topic_id);

CREATE TABLE IF NOT EXISTS topic_mentions (
  id TEXT PRIMARY KEY,
  topic_id TEXT,
  passage_id TEXT,
  edition_id TEXT,
  work_id TEXT,
  count INTEGER DEFAULT 1,
  method TEXT,
  confidence TEXT
);
CREATE INDEX IF NOT EXISTS idx_tm_topic ON topic_mentions(topic_id);
CREATE INDEX IF NOT EXISTS idx_tm_work ON topic_mentions(work_id);

CREATE TABLE IF NOT EXISTS sources (
  id TEXT PRIMARY KEY,
  name TEXT,
  base_url TEXT,
  kind TEXT,
  license TEXT,
  notes TEXT,
  last_harvested_at TEXT,
  item_count INTEGER
);

CREATE TABLE IF NOT EXISTS harvest_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  source TEXT,
  query TEXT,
  cursor TEXT,
  items INTEGER DEFAULT 0,
  errors INTEGER DEFAULT 0,
  started_at TEXT,
  finished_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_harvest_source ON harvest_log(source);

-- Internal pipeline tables (not part of the public export contract)
CREATE TABLE IF NOT EXISTS norm_meta (
  edition_id TEXT PRIMARY KEY,
  source TEXT,
  relevance INTEGER DEFAULT 0,
  category TEXT,
  subcategory TEXT,
  type_guess TEXT,
  base_title TEXT,
  norm_title TEXT,
  norm_author TEXT,
  work_key TEXT,
  author_name TEXT,
  commentator TEXT,
  translator TEXT,
  editor_name TEXT,
  title_sa TEXT,
  title_translit TEXT,
  title_en TEXT,
  pages_guess INTEGER,
  year_guess TEXT,
  language_guess TEXT,
  script_guess TEXT,
  text_path TEXT,
  updated_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_norm_work_key ON norm_meta(work_key);
CREATE INDEX IF NOT EXISTS idx_norm_relevance ON norm_meta(relevance);
CREATE INDEX IF NOT EXISTS idx_norm_base_title ON norm_meta(base_title);

CREATE TABLE IF NOT EXISTS text_files (
  edition_id TEXT PRIMARY KEY,
  path TEXT,
  bytes_gz INTEGER DEFAULT 0,
  bytes_raw INTEGER DEFAULT 0,
  pages INTEGER DEFAULT 0,
  sha256 TEXT,
  fetched_at TEXT,
  status TEXT,
  notes TEXT
);

-- FTS5 (standalone; rowid mirrors the base table rowid; rebuilt by index.py)
CREATE VIRTUAL TABLE IF NOT EXISTS passages_fts USING fts5(
  text, translation, tokenize = 'unicode61 remove_diacritics 2'
);
CREATE VIRTUAL TABLE IF NOT EXISTS works_fts USING fts5(
  title_sa, title_translit, title_en, aliases, description, tokenize = 'unicode61 remove_diacritics 2'
);
CREATE VIRTUAL TABLE IF NOT EXISTS editions_fts USING fts5(
  title, author, publisher, tokenize = 'unicode61 remove_diacritics 2'
);
CREATE VIRTUAL TABLE IF NOT EXISTS topics_fts USING fts5(
  name, aliases, description, tokenize = 'unicode61 remove_diacritics 2'
);
