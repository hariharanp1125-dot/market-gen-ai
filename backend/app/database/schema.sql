-- SQLite schema for MarketMind AI Day 1 workflow persistence

CREATE TABLE IF NOT EXISTS workflow_runs (
    run_id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    business_name TEXT NOT NULL,
    campaign_goal TEXT NOT NULL,
    total_budget REAL NOT NULL,
    campaign_duration_days INTEGER NOT NULL,
    approval_status TEXT NOT NULL,
    workflow_status TEXT NOT NULL,
    data_status TEXT NOT NULL,
    state_json TEXT NOT NULL,
    final_report_json TEXT NOT NULL,
    errors_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS agent_outputs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL,
    agent_order INTEGER NOT NULL,
    agent_id TEXT NOT NULL,
    agent_name TEXT NOT NULL,
    status TEXT NOT NULL,
    output_json TEXT NOT NULL,
    executed_at TEXT NOT NULL,
    FOREIGN KEY (run_id) REFERENCES workflow_runs(run_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_agent_outputs_run_id ON agent_outputs (run_id);

CREATE TABLE IF NOT EXISTS campaign_briefs (
    brief_id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    business_name TEXT NOT NULL,
    industry TEXT NOT NULL,
    location TEXT NOT NULL,
    product_or_offer TEXT NOT NULL,
    target_audience TEXT NOT NULL,
    campaign_goal TEXT NOT NULL,
    total_budget REAL NOT NULL,
    campaign_duration_days INTEGER NOT NULL,
    target_registrations INTEGER NOT NULL,
    primary_conversion TEXT NOT NULL,
    secondary_conversion TEXT NOT NULL,
    brand_tone TEXT NOT NULL,
    approved_claims_json TEXT NOT NULL,
    prohibited_claims_json TEXT NOT NULL,
    human_approval_decision TEXT NOT NULL,
    analysis_json TEXT,
    analytics_json TEXT
);

CREATE TABLE IF NOT EXISTS campaign_registrations (
    registration_id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL,
    email_normalized TEXT UNIQUE NOT NULL,
    audience_segment TEXT NOT NULL,
    offer_interest TEXT NOT NULL,
    email_consent INTEGER NOT NULL DEFAULT 0,
    marketing_emails_allowed INTEGER NOT NULL DEFAULT 0,
    city TEXT,
    utm_source TEXT,
    is_simulated INTEGER NOT NULL DEFAULT 1
);
