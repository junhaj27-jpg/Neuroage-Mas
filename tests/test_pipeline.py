import json
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
import shutil
import uuid
from fastapi.testclient import TestClient
from neuroage.api import create_app
from neuroage.core import FEATURES, Predictor, make_preprocessor
from neuroage.train import load_data, split

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / 'artifacts/demo/mlp'


def test_split_and_preprocessing():
    df = load_data(ROOT / 'data/synthetic.csv')
    tr, va, te = split(df, 42)
    groups = [set(df.iloc[x].participant_id) for x in [tr, va, te]]
    assert all(not groups[i] & groups[j] for i, j in [(0, 1), (0, 2), (1, 2)])
    assert len(set(tr) | set(va) | set(te)) == len(df)
    pp = make_preprocessor().fit(df.iloc[tr][FEATURES])
    predictor = Predictor(ARTIFACT)
    np.testing.assert_allclose(pp.transform(df.iloc[te][FEATURES]), predictor.transform(df.iloc[te]), rtol=1e-6, atol=1e-6)
    np.testing.assert_allclose(pp['impute'].statistics_, np.nanmedian(df.iloc[tr][FEATURES], axis=0))
    altered = df.copy()
    altered.loc[np.r_[va, te], FEATURES] = 1e8
    pp2 = make_preprocessor().fit(altered.iloc[tr][FEATURES])
    np.testing.assert_array_equal(pp['scale'].mean_, pp2['scale'].mean_)
    np.testing.assert_array_equal(split(df, 42)[0], tr)


@pytest.fixture
def client():
    with TestClient(create_app(ARTIFACT)) as c:
        yield c


@pytest.fixture
def payload():
    return json.loads((ROOT / 'data/request.json').read_text())


def test_health_predict_bag_and_no_reload(client, payload, monkeypatch):
    assert client.get('/health').status_code == 200
    expected = float(Predictor(ARTIFACT).predict(pd.DataFrame([payload['features']]))[0])
    monkeypatch.setattr(Predictor, '__init__', lambda *args: pytest.fail('Reloaded artifact per request'))
    response = client.post('/predict', json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data['predicted_brain_age'] == pytest.approx(expected)
    assert data['bag'] == pytest.approx(expected-payload['actual_age'])
    assert data['model_version'] == 'tabular-mlp-1.0.0'
    payload['actual_age'] += 10
    changed = client.post('/predict', json=payload).json()
    assert changed['predicted_brain_age'] == data['predicted_brain_age']
    assert changed['bag'] == pytest.approx(data['bag']-10)
    del payload['actual_age']
    assert 'bag' not in client.post('/predict', json=payload).json()


@pytest.mark.parametrize('bad', ['missing_roi', 'string', 'bool', 'extra', 'age_feature', 'age_string', 'huge'])
def test_invalid_requests(client, payload, bad):
    if bad == 'missing_roi':
        del payload['features']['roi_66']
    elif bad == 'string':
        payload['features']['bmi'] = '25'
    elif bad == 'bool':
        payload['features']['bmi'] = True
    elif bad == 'extra':
        payload['features']['unknown'] = 1
    elif bad == 'age_feature':
        payload['features']['age'] = 60
    elif bad == 'age_string':
        payload['actual_age'] = '60'
    elif bad == 'huge':
        payload['features']['roi_01'] = 1e100
    assert client.post('/predict', json=payload).status_code == 422


@pytest.mark.parametrize('value', ['NaN', 'Infinity', '-Infinity'])
def test_nonfinite(client, payload, value):
    raw = json.dumps(payload).replace(str(payload['features']['roi_01']), value, 1)
    # FastAPI's default error serialization can itself reject NaN; custom handler
    # below guarantees a valid 422 response for malformed numeric JSON.
    assert client.post('/predict', content=raw, headers={'content-type': 'application/json'}).status_code == 422


def test_null_imputation_and_reordered_keys(client, payload):
    payload['features']['roi_01'] = None
    a = client.post('/predict', json=payload)
    payload['features'] = dict(reversed(list(payload['features'].items())))
    assert a.status_code == 200
    assert client.post('/predict', json=payload).json() == a.json()


@pytest.fixture
def artifact_tmp():
    path = ROOT / '.test-work' / str(uuid.uuid4())
    path.mkdir(parents=True)
    try:
        yield path
    finally:
        shutil.rmtree(path)


def test_artifact_errors(artifact_tmp):
    tmp_path = artifact_tmp
    with pytest.raises(FileNotFoundError):
        Predictor(tmp_path)
    (tmp_path / 'weights.pt').write_bytes((ARTIFACT / 'weights.pt').read_bytes()+b'corrupt')
    (tmp_path / 'metadata.json').write_bytes((ARTIFACT / 'metadata.json').read_bytes())
    with pytest.raises(ValueError, match='checksum'):
        Predictor(tmp_path)
    m = json.loads((ARTIFACT / 'metadata.json').read_text())
    m['features'] = list(reversed(m['features']))
    (tmp_path / 'metadata.json').write_text(json.dumps(m))
    with pytest.raises(ValueError, match='schema'):
        Predictor(tmp_path)
