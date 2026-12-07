-- SQLite schema v1. No subject rows or inference payloads.
-- Aggregate training preprocessing statistics are stored with artifact metadata.
CREATE TABLE IF NOT EXISTS datasets (
    dataset_sha256 TEXT PRIMARY KEY CHECK(length(dataset_sha256) = 64),
    source TEXT NOT NULL,
    participant_count INTEGER NOT NULL CHECK(participant_count > 0),
    record_count INTEGER NOT NULL CHECK(record_count >= participant_count),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE TABLE IF NOT EXISTS experiment_runs (
    run_id TEXT PRIMARY KEY,
    dataset_sha256 TEXT NOT NULL REFERENCES datasets(dataset_sha256),
    seed INTEGER NOT NULL,
    environment_json TEXT NOT NULL CHECK(json_valid(environment_json)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE TABLE IF NOT EXISTS dataset_splits (
    run_id TEXT NOT NULL REFERENCES experiment_runs(run_id),
    role TEXT NOT NULL CHECK(role IN ('train','validation','test')),
    participant_count INTEGER NOT NULL CHECK(participant_count > 0),
    record_count INTEGER NOT NULL CHECK(record_count >= participant_count),
    PRIMARY KEY (run_id, role)
);
CREATE TABLE IF NOT EXISTS model_results (
    result_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES experiment_runs(run_id),
    model_name TEXT NOT NULL,
    parameters_json TEXT NOT NULL CHECK(json_valid(parameters_json)),
    training_seconds REAL NOT NULL CHECK(training_seconds >= 0),
    validation_mae REAL NOT NULL CHECK(validation_mae >= 0),
    test_mae REAL NOT NULL CHECK(test_mae >= 0),
    test_rmse REAL NOT NULL CHECK(test_rmse >= 0),
    UNIQUE(run_id, model_name)
);
CREATE TABLE IF NOT EXISTS model_artifacts (
    artifact_id TEXT PRIMARY KEY CHECK(length(artifact_id) = 64),
    model_version TEXT NOT NULL,
    input_columns_json TEXT NOT NULL CHECK(json_valid(input_columns_json)),
    preprocessing_json TEXT NOT NULL CHECK(json_valid(preprocessing_json)),
    weights_sha256 TEXT NOT NULL CHECK(length(weights_sha256) = 64),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
-- One identical artifact can be reused by more than one measured run.
CREATE TABLE IF NOT EXISTS result_artifacts (
    result_id TEXT NOT NULL REFERENCES model_results(result_id),
    artifact_id TEXT NOT NULL REFERENCES model_artifacts(artifact_id),
    PRIMARY KEY (result_id, artifact_id)
);
CREATE TABLE IF NOT EXISTS inference_events (
    request_id TEXT PRIMARY KEY,
    artifact_id TEXT NOT NULL REFERENCES model_artifacts(artifact_id),
    status_code INTEGER NOT NULL CHECK(status_code BETWEEN 100 AND 599),
    elapsed_ms REAL NOT NULL CHECK(elapsed_ms >= 0),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE INDEX IF NOT EXISTS inference_artifact_time ON inference_events(artifact_id, created_at);
CREATE VIEW IF NOT EXISTS model_comparison AS
SELECT r.run_id, r.seed, d.source, m.model_name, m.validation_mae,
       m.test_mae, m.test_rmse, m.training_seconds,
       s.participant_count AS test_participants, s.record_count AS test_records
FROM model_results m
JOIN experiment_runs r ON r.run_id = m.run_id
JOIN datasets d ON d.dataset_sha256 = r.dataset_sha256
JOIN dataset_splits s ON s.run_id = r.run_id AND s.role = 'test';
