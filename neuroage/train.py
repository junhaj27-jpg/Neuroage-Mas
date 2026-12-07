import argparse
import copy
import hashlib
import json
import platform
import time
from pathlib import Path
import numpy as np
import pandas as pd
import sklearn
import torch
import xgboost
from sklearn.dummy import DummyRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.model_selection import GroupShuffleSplit
from xgboost import XGBRegressor
from .core import FEATURES, SOURCE, MLP, Predictor, make_preprocessor, save_bundle


def split(frame, seed):
    a, test = next(GroupShuffleSplit(n_splits=1, test_size=.2, random_state=seed).split(frame, groups=frame.participant_id))
    train, val = next(GroupShuffleSplit(n_splits=1, test_size=.25, random_state=seed).split(frame.iloc[a], groups=frame.iloc[a].participant_id))
    return a[train], a[val], test


def load_data(path):
    frame = pd.read_csv(path)
    required = ['participant_id', 'age'] + FEATURES
    if set(required) - set(frame):
        raise ValueError('Missing required data columns')
    if frame.participant_id.isna().any() or frame.participant_id.nunique() < 10:
        raise ValueError('Need at least 10 non-null participant IDs')
    x = frame[FEATURES].to_numpy(dtype=float)
    if np.isinf(x).any() or not np.isfinite(frame.age.to_numpy(dtype=float)).all():
        raise ValueError('Non-finite data')
    return frame


def run(data, out, seed=42, epochs=250, source=None, database=None):
    if not source:
        raise ValueError('Explicit dataset provenance is required')
    torch.set_num_threads(1)
    torch.manual_seed(seed)
    np.random.seed(seed)
    torch.use_deterministic_algorithms(True)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    df = load_data(data)
    tr, va, te = split(df, seed)
    pp = make_preprocessor()
    start = time.perf_counter()
    xtr = pp.fit_transform(df.iloc[tr][FEATURES]).astype(np.float32)
    xv = pp.transform(df.iloc[va][FEATURES]).astype(np.float32)
    preprocessing_seconds = time.perf_counter() - start
    yt, yv = df.iloc[tr].age.to_numpy(), df.iloc[va].age.to_numpy()
    manifest = {name: {'participants': sorted(df.iloc[idx].participant_id.unique().tolist()),
                       'records': len(idx)} for name, idx in [('train', tr), ('validation', va), ('test', te)]}
    (out / 'split.json').write_text(json.dumps(manifest, indent=2))
    environment = {'platform': platform.platform(), 'processor': platform.processor(),
                   'python': platform.python_version(), 'torch': torch.__version__,
                   'numpy': np.__version__, 'sklearn': sklearn.__version__, 'xgboost': xgboost.__version__,
                   'device': 'cpu', 'torch_threads': 1, 'xgboost_threads': 1,
                   'blas_threads': 'library default; not explicitly limited'}
    models = {
        'Dummy': [DummyRegressor(strategy='mean')],
        'Ridge': [Ridge(alpha=a) for a in [1., 10., 100.]],
        'XGBoost': [XGBRegressor(n_estimators=n, max_depth=3, learning_rate=.05, random_state=seed, n_jobs=1) for n in [80, 160]],
    }
    fitted, results = {}, []
    for name, candidates in models.items():
        start = time.perf_counter()
        best = None
        for candidate in candidates:
            candidate.fit(xtr, yt)
            score = float(mean_absolute_error(yv, candidate.predict(xv)))
            if best is None or score < best[0]:
                best = score, candidate
        fitted[name] = best[1]
        results.append({'model': name, 'validation_mae': best[0], 'training_seconds': time.perf_counter()-start,
                        'selected_parameters': {k: ('NaN' if isinstance(v, float) and not np.isfinite(v) else v)
                                                for k, v in best[1].get_params().items()}})
    start = time.perf_counter()
    mean, scale = yt.mean(), yt.std()
    tx, ty = torch.from_numpy(xtr), torch.tensor((yt-mean)/scale, dtype=torch.float32)
    vx = torch.from_numpy(xv)
    best = None
    for width in [32, 64]:
        torch.manual_seed(seed)
        model = MLP(width)
        optimizer = torch.optim.Adam(model.parameters(), lr=.003, weight_decay=.001)
        stale = 0
        local_best = float('inf')
        for epoch in range(epochs):
            model.train()
            optimizer.zero_grad()
            loss = torch.nn.functional.mse_loss(model(tx), ty)
            loss.backward()
            optimizer.step()
            model.eval()
            with torch.inference_mode():
                score = float(mean_absolute_error(yv, model(vx).numpy()*scale+mean))
            if score < local_best:
                local_best, stale = score, 0
            else:
                stale += 1
            if best is None or score < best[0]:
                best = score, copy.deepcopy(model.state_dict()), width, epoch+1
            if stale >= 35:
                break
    model = MLP(best[2])
    model.load_state_dict(best[1])
    model.eval()
    elapsed = time.perf_counter()-start
    provenance = source or SOURCE
    save_bundle(out / 'mlp', model, pp, best[2], mean, scale,
                {'seed': seed, 'source': provenance, 'best_epoch': best[3],
                 'data_sha256': hashlib.sha256(Path(data).read_bytes()).hexdigest()})
    with torch.inference_mode():
        reference = model(vx).numpy()*scale+mean
    np.testing.assert_allclose(Predictor(out / 'mlp').predict(df.iloc[va]), reference, rtol=1e-6, atol=1e-5)
    results.append({'model': 'PyTorch MLP', 'validation_mae': best[0], 'training_seconds': elapsed,
                    'selected_parameters': {'width': best[2], 'checkpoint_epoch': best[3], 'max_epochs': epochs}})
    # Test set is transformed and scored only after all validation decisions are complete.
    xtest = pp.transform(df.iloc[te][FEATURES]).astype(np.float32)
    for row in results:
        pred = Predictor(out / 'mlp').predict(df.iloc[te]) if row['model'] == 'PyTorch MLP' else fitted[row['model']].predict(xtest)
        row.update(test_mae=float(mean_absolute_error(df.iloc[te].age, pred)),
                   test_rmse=float(np.sqrt(mean_squared_error(df.iloc[te].age, pred))),
                   test_participants=df.iloc[te].participant_id.nunique(), test_records=len(te), seed=seed, source=provenance)
    report = {'environment': environment, 'splits': manifest, 'preprocessing_seconds': preprocessing_seconds,
              'selection': 'Validation MAE; independent test used once for final comparison; no test-based deployment selection',
              'results': results}
    (out / 'metrics.json').write_text(json.dumps(report, indent=2, default=str))
    if database:
        from .database import Catalog
        Catalog(database).import_run(out)
    print(json.dumps(results, indent=2, default=str))
    return report


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--data', default='data/synthetic.csv')
    p.add_argument('--out', default='artifacts/demo')
    p.add_argument('--seed', type=int, default=42)
    p.add_argument('--epochs', type=int, default=250)
    p.add_argument('--source', required=True, help='Explicit dataset provenance and usage permission')
    p.add_argument('--db', help='Optional SQLite catalog path; store completed experiment metadata')
    a = p.parse_args()
    run(a.data, a.out, a.seed, a.epochs, a.source, a.db)
