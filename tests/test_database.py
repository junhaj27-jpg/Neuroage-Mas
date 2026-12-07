import json
from pathlib import Path
import shutil
import sqlite3
import uuid
from contextlib import closing
import pytest
from fastapi.testclient import TestClient
from neuroage.api import create_app
from neuroage.database import Catalog

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def workspace():
    path = ROOT/'.test-work'/str(uuid.uuid4())
    path.mkdir(parents=True)
    try:
        yield path
    finally:
        shutil.rmtree(path)


def test_import_idempotency_and_comparison(workspace):
    catalog = Catalog(workspace/'catalog.sqlite3')
    first = catalog.import_run(ROOT/'artifacts/demo')
    assert catalog.import_run(ROOT/'artifacts/demo') == first
    result = catalog.inspect()
    assert result['schema_version'] == 1
    assert result['integrity'] == 'ok'
    assert result['foreign_key_errors'] == []
    assert result['counts'] == dict(datasets=1,experiment_runs=1,dataset_splits=3,
                                    model_results=4,model_artifacts=1,result_artifacts=1,inference_events=0)
    reference = json.loads((ROOT/'artifacts/demo/metrics.json').read_text())
    by_model = {r['model']:r for r in reference['results']}
    for row in result['comparison']:
        assert row['test_mae'] == by_model[row['model_name']]['test_mae']
        assert (row['test_participants'],row['test_records']) == (48,96)
    with catalog.connect() as db:
        with pytest.raises(sqlite3.IntegrityError):
            db.execute("INSERT INTO inference_events(request_id,artifact_id,status_code,elapsed_ms) VALUES('bad','missing',200,1)")


def test_failed_import_rolls_back(workspace):
    run = workspace/'run'
    shutil.copytree(ROOT/'artifacts/demo', run)
    report = json.loads((run/'metrics.json').read_text())
    report['results'][1]['training_seconds'] = -1
    (run/'metrics.json').write_text(json.dumps(report))
    catalog = Catalog(workspace/'catalog.sqlite3')
    with pytest.raises(sqlite3.IntegrityError):
        catalog.import_run(run)
    assert not any(catalog.inspect()['counts'].values())


def test_overlap_rejected(workspace):
    run = workspace/'run'
    shutil.copytree(ROOT/'artifacts/demo', run)
    report = json.loads((run/'metrics.json').read_text())
    report['splits']['test']['participants'][0] = report['splits']['train']['participants'][0]
    (run/'metrics.json').write_text(json.dumps(report))
    catalog = Catalog(workspace/'catalog.sqlite3')
    with pytest.raises(ValueError,match='overlap'):
        catalog.import_run(run)
    assert not any(catalog.inspect()['counts'].values())


def test_schema_version_and_existing_database_protected(workspace):
    path = workspace/'foreign.sqlite3'
    with closing(sqlite3.connect(path)) as db:
        db.execute('CREATE TABLE unrelated(id INTEGER)')
    with pytest.raises(ValueError,match='Unversioned'):
        Catalog(path)
    with closing(sqlite3.connect(path)) as db:
        db.execute('PRAGMA user_version=99')
    with pytest.raises(ValueError,match='version'):
        Catalog(path)


def test_api_persists_only_processing_metadata(workspace):
    path = workspace/'catalog.sqlite3'
    payload = json.loads((ROOT/'data/request.json').read_text())
    with TestClient(create_app(ROOT/'artifacts/demo/mlp', database=path)) as client:
        assert client.get('/health').status_code == 200
        assert client.post('/predict',json=payload).status_code == 200
        del payload['features']['roi_66']
        assert client.post('/predict',json=payload).status_code == 422
    catalog = Catalog(path)
    with catalog.connect() as db:
        rows = db.execute('SELECT * FROM inference_events ORDER BY rowid').fetchall()
        assert [r['status_code'] for r in rows] == [200,422]
        assert all(r['elapsed_ms'] >= 0 for r in rows)
        assert set(rows[0].keys()) == {'request_id','artifact_id','status_code','elapsed_ms','created_at'}
        assert db.execute('SELECT COUNT(*) FROM model_artifacts').fetchone()[0] == 1
        assert db.execute('PRAGMA foreign_key_check').fetchall() == []


def test_telemetry_failure_does_not_change_prediction(workspace,monkeypatch):
    def fail(*args):
        raise sqlite3.OperationalError('simulated telemetry failure')
    payload = json.loads((ROOT/'data/request.json').read_text())
    with TestClient(create_app(ROOT/'artifacts/demo/mlp', database=workspace/'catalog.sqlite3')) as client:
        monkeypatch.setattr(Catalog,'log_inference',fail)
        assert client.post('/predict',json=payload).status_code == 200
