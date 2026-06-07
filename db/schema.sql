CREATE EXTENSION IF NOT EXISTS "pgcrypto";

CREATE TABLE groups (
  id TEXT PRIMARY KEY,
  client_id TEXT,
  group_name TEXT,
  pt_zalo_id TEXT,
  created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE clients (
  id TEXT PRIMARY KEY DEFAULT gen_random_uuid()::TEXT,
  name TEXT NOT NULL,
  zalo_id TEXT UNIQUE,
  group_id TEXT REFERENCES groups(id),
  goal TEXT,
  personality TEXT,
  psychological_state TEXT,
  is_active BOOLEAN DEFAULT TRUE,
  joined_at DATE DEFAULT CURRENT_DATE
);

CREATE TABLE measurements (
  id SERIAL PRIMARY KEY,
  client_id TEXT REFERENCES clients(id) ON DELETE CASCADE,
  recorded_at DATE NOT NULL,
  weight_kg REAL,
  chest_cm REAL,
  waist_cm REAL,
  hip_cm REAL,
  thigh_cm REAL,
  notes TEXT
);

CREATE TABLE workouts (
  id SERIAL PRIMARY KEY,
  client_id TEXT REFERENCES clients(id) ON DELETE CASCADE,
  week_start DATE NOT NULL,
  plan_text TEXT,
  nutrition_text TEXT,
  created_by TEXT DEFAULT 'ai'
);

CREATE TABLE meals (
  id SERIAL PRIMARY KEY,
  client_id TEXT REFERENCES clients(id) ON DELETE CASCADE,
  meal_time TIMESTAMPTZ NOT NULL,
  image_url TEXT,
  ai_feedback TEXT,
  sent_to_client BOOLEAN DEFAULT FALSE
);

CREATE TABLE media (
  id SERIAL PRIMARY KEY,
  client_id TEXT REFERENCES clients(id) ON DELETE CASCADE,
  session_date DATE,
  media_type TEXT,
  file_url TEXT,
  notes TEXT
);

CREATE TABLE checklist (
  id SERIAL PRIMARY KEY,
  client_id TEXT REFERENCES clients(id) ON DELETE CASCADE,
  check_date DATE NOT NULL,
  before_after BOOLEAN DEFAULT FALSE,
  workout_plan BOOLEAN DEFAULT FALSE,
  daily_care BOOLEAN DEFAULT FALSE,
  good_clip BOOLEAN DEFAULT FALSE,
  improve_clip BOOLEAN DEFAULT FALSE,
  meal_reaction BOOLEAN DEFAULT FALSE,
  UNIQUE(client_id, check_date)
);

CREATE TABLE messages (
  id TEXT PRIMARY KEY,
  group_id TEXT REFERENCES groups(id),
  sender_id TEXT,
  content TEXT,
  media_url TEXT,
  media_type TEXT,
  timestamp TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE cron_logs (
  id SERIAL PRIMARY KEY,
  job_type TEXT NOT NULL,
  client_id TEXT REFERENCES clients(id) ON DELETE SET NULL,
  group_id TEXT,
  message_sent TEXT,
  status TEXT NOT NULL DEFAULT 'pending',
  error_msg TEXT,
  executed_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE message_templates (
  id SERIAL PRIMARY KEY,
  job_type TEXT NOT NULL,
  name TEXT NOT NULL,
  content TEXT NOT NULL,
  is_active BOOLEAN DEFAULT TRUE,
  updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_checklist_date ON checklist(check_date);
CREATE INDEX idx_checklist_client ON checklist(client_id);
CREATE INDEX idx_cron_logs_executed_at ON cron_logs(executed_at DESC);
CREATE INDEX idx_cron_logs_status ON cron_logs(status);
CREATE INDEX idx_messages_group ON messages(group_id, timestamp DESC);
CREATE INDEX idx_meals_client_time ON meals(client_id, meal_time DESC);
