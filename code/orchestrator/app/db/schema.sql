-- XFAiImageAgent schema v1
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS schema_version (
  version INTEGER NOT NULL PRIMARY KEY
);

CREATE TABLE IF NOT EXISTS settings (
  key TEXT NOT NULL PRIMARY KEY,
  value_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS projects (
  id TEXT NOT NULL PRIMARY KEY,
  name TEXT NOT NULL,
  root_path TEXT NOT NULL,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sessions (
  id TEXT NOT NULL PRIMARY KEY,
  project_id TEXT NOT NULL REFERENCES projects(id),
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS messages (
  id TEXT NOT NULL PRIMARY KEY,
  session_id TEXT NOT NULL REFERENCES sessions(id),
  role TEXT NOT NULL,
  text TEXT NOT NULL,
  job_id TEXT,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS jobs (
  id TEXT NOT NULL PRIMARY KEY,
  type TEXT NOT NULL,
  status TEXT NOT NULL,
  workflow_id TEXT,
  workflow_hash TEXT,
  seed INTEGER,
  params_json TEXT,
  progress_json TEXT,
  error_code TEXT,
  created_at TEXT NOT NULL,
  finished_at TEXT
);

CREATE TABLE IF NOT EXISTS assets (
  id TEXT NOT NULL PRIMARY KEY,
  job_id TEXT,
  session_id TEXT,
  path TEXT NOT NULL,
  w INTEGER,
  h INTEGER,
  sha256 TEXT,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS session_state (
  session_id TEXT NOT NULL PRIMARY KEY REFERENCES sessions(id),
  current_asset_id TEXT
);

CREATE TABLE IF NOT EXISTS workflow_pins (
  id TEXT NOT NULL PRIMARY KEY,
  name TEXT NOT NULL,
  kind TEXT NOT NULL,
  path TEXT NOT NULL,
  hash TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS export_records (
  id TEXT NOT NULL PRIMARY KEY,
  asset_id TEXT,
  kind TEXT NOT NULL,
  path TEXT NOT NULL,
  spec_json TEXT,
  created_at TEXT NOT NULL
);
