"""SQLite experiment catalog. Weights stay on disk; request bodies are never stored."""
import argparse
from contextlib import contextmanager
import hashlib
import json
import math
from pathlib import Path
import sqlite3
import uuid


def encode(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(',', ':'))


def digest(value):
    return hashlib.sha256(encode(value).encode('utf-8')).hexdigest()


class Catalog:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            version = db.execute('PRAGMA user_version').fetchone()[0]
            if version not in (0, 1):
                raise ValueError(f'Unsupported database schema version: {version}')
            if version == 0:
                if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchone():
                    raise ValueError('Unversioned existing database; choose a new catalog file')
                sql = Path(__file__).with_name('schema.sql').read_text(encoding='utf-8')
                db.executescript('BEGIN IMMEDIATE;\n' + sql + '\nPRAGMA user_version = 1;\nCOMMIT;')

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys = ON')
        try:
            with db:
                yield db
        finally:
            db.close()

    def _register_artifact(self, db, metadata):
        artifact_id = digest(metadata)
        preprocessing = {key: metadata[key] for key in ['medians', 'means', 'scales', 'target_mean', 'target_scale']}
        db.execute('INSERT INTO model_artifacts '
                   '(artifact_id,model_version,input_columns_json,preprocessing_json,weights_sha256) VALUES(?,?,?,?,?) ON CONFLICT(artifact_id) DO NOTHING',
                   (artifact_id, metadata['version'], encode(metadata['features']), encode(preprocessing), metadata['weights_sha256']))
        return artifact_id

    def register_artifact(self, metadata):
        with self.connect() as db:
            return self._register_artifact(db, metadata)

    def import_run(self, folder):
        """Atomically import a completed report and checksum-verified MLP bundle."""
        folder = Path(folder)
        report = json.loads((folder/'metrics.json').read_text(encoding='utf-8'))
        metadata = json.loads((folder/'mlp/metadata.json').read_text(encoding='utf-8'))
        actual = hashlib.sha256((folder/'mlp/weights.pt').read_bytes()).hexdigest()
        if actual != metadata['weights_sha256']:
            raise ValueError('Artifact checksum mismatch')
        encode(report)  # Reject NaN/Infinity before touching catalog data.
        splits = report['splits']
        groups = [set(splits[role]['participants']) for role in ['train','validation','test']]
        if any(len(splits[role]['participants']) != len(set(splits[role]['participants'])) for role in ['train','validation','test']):
            raise ValueError('Duplicate participant IDs within split')
        if any(groups[i] & groups[j] for i,j in [(0,1),(0,2),(1,2)]):
            raise ValueError('Participant overlap in split manifest')
        if not report['results'] or len({r['model'] for r in report['results']}) != len(report['results']):
            raise ValueError('Missing or duplicate model results')
        for row in report['results']:
            if (row['source'] != metadata['source'] or row['seed'] != metadata['seed']
                    or row['test_participants'] != len(groups[2]) or row['test_records'] != splits['test']['records']):
                raise ValueError('Report provenance or test counts mismatch')
        run_id = digest({'report':report,'artifact':metadata})
        participants = sum(map(len,groups))
        records = sum(s['records'] for s in splits.values())
        with self.connect() as db:
            db.execute('INSERT INTO datasets(dataset_sha256,source,participant_count,record_count) VALUES(?,?,?,?) ON CONFLICT(dataset_sha256) DO NOTHING',
                       (metadata['data_sha256'],metadata['source'],participants,records))
            previous = db.execute('SELECT source,participant_count,record_count FROM datasets WHERE dataset_sha256=?', (metadata['data_sha256'],)).fetchone()
            if tuple(previous) != (metadata['source'],participants,records):
                raise ValueError('Conflicting metadata for dataset fingerprint')
            db.execute('INSERT INTO experiment_runs(run_id,dataset_sha256,seed,environment_json) VALUES(?,?,?,?) ON CONFLICT(run_id) DO NOTHING',
                       (run_id,metadata['data_sha256'],metadata['seed'],encode(report['environment'])))
            for role in ['train','validation','test']:
                s = splits[role]
                db.execute('INSERT INTO dataset_splits VALUES(?,?,?,?) ON CONFLICT(run_id,role) DO NOTHING',
                           (run_id,role,len(set(s['participants'])),s['records']))
            artifact_id = self._register_artifact(db,metadata)
            for row in report['results']:
                result_id = digest([run_id,row['model']])
                db.execute('INSERT INTO model_results VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(run_id,model_name) DO NOTHING',
                           (result_id,run_id,row['model'],encode(row['selected_parameters']),row['training_seconds'],
                            row['validation_mae'],row['test_mae'],row['test_rmse']))
                if row['model'] == 'PyTorch MLP':
                    db.execute('INSERT INTO result_artifacts VALUES(?,?) ON CONFLICT(result_id,artifact_id) DO NOTHING',(result_id,artifact_id))
        return run_id

    def log_inference(self, artifact_id, status_code, elapsed_ms):
        if not math.isfinite(elapsed_ms) or elapsed_ms < 0:
            raise ValueError('Invalid elapsed time')
        request_id = str(uuid.uuid4())
        with self.connect() as db:
            db.execute('INSERT INTO inference_events(request_id,artifact_id,status_code,elapsed_ms) VALUES(?,?,?,?)',
                       (request_id,artifact_id,status_code,elapsed_ms))
        return request_id

    def inspect(self):
        tables = ['datasets','experiment_runs','dataset_splits','model_results','model_artifacts','result_artifacts','inference_events']
        with self.connect() as db:
            return {'schema_version':db.execute('PRAGMA user_version').fetchone()[0],
                    'integrity':db.execute('PRAGMA integrity_check').fetchone()[0],
                    'foreign_key_errors':[list(r) for r in db.execute('PRAGMA foreign_key_check')],
                    'counts':{t:db.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0] for t in tables},
                    'comparison':[dict(r) for r in db.execute('SELECT * FROM model_comparison ORDER BY run_id, test_mae')]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', required=True)
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('init')
    imp = sub.add_parser('import-run')
    imp.add_argument('--run',default='artifacts/demo')
    sub.add_parser('inspect')
    args = parser.parse_args()
    catalog = Catalog(args.db)
    if args.command == 'import-run':
        print(json.dumps({'run_id':catalog.import_run(args.run)}))
    else:
        print(json.dumps(catalog.inspect(),ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()
