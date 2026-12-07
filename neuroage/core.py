import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from torch import nn

FEATURES = ['sex', 'bmi', 'systolic_bp', 'diastolic_bp'] + [f'roi_{i:02d}' for i in range(1, 67)]
VERSION = 'tabular-mlp-1.0.0'
SOURCE = 'Repository synthetic fixture, seed 42; no human participants or MRI volumes'


def make_preprocessor():
    return Pipeline([('impute', SimpleImputer(strategy='median', keep_empty_features=True)),
                     ('scale', StandardScaler())])


class MLP(nn.Module):
    def __init__(self, width=32):
        super().__init__()
        self.layers = nn.Sequential(nn.Linear(len(FEATURES), width), nn.ReLU(),
                                    nn.Linear(width, 16), nn.ReLU(), nn.Linear(16, 1))

    def forward(self, x):
        return self.layers(x).squeeze(-1)


def save_bundle(path, model, preprocessor, width, mean, scale, metadata):
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    torch.save(model.state_dict(), path / 'weights.pt')
    # Plain JSON preprocessing avoids executable pickle artifacts in serving.
    info = dict(metadata, version=VERSION, features=FEATURES, width=width,
                target_mean=float(mean), target_scale=float(scale),
                medians=preprocessor['impute'].statistics_.tolist(),
                means=preprocessor['scale'].mean_.tolist(),
                scales=preprocessor['scale'].scale_.tolist(),
                weights_sha256=hashlib.sha256((path / 'weights.pt').read_bytes()).hexdigest())
    (path / 'metadata.json').write_text(json.dumps(info, indent=2), encoding='utf-8')


class Predictor:
    def __init__(self, path):
        path = Path(path)
        self.metadata = json.loads((path / 'metadata.json').read_text(encoding='utf-8'))
        m = self.metadata
        if m['features'] != FEATURES or m['version'] != VERSION:
            raise ValueError('Unsupported artifact schema/version')
        if hashlib.sha256((path / 'weights.pt').read_bytes()).hexdigest() != m['weights_sha256']:
            raise ValueError('Artifact checksum mismatch')
        for key in ['medians', 'means', 'scales']:
            a = np.asarray(m[key])
            if a.shape != (len(FEATURES),) or not np.isfinite(a).all():
                raise ValueError('Invalid preprocessing artifact')
        if (np.any(np.asarray(m['scales']) <= 0) or m['target_scale'] <= 0
                or not np.isfinite([m['target_scale'], m['target_mean']]).all()):
            raise ValueError('Invalid scale')
        self.model = MLP(m['width'])
        self.model.load_state_dict(torch.load(path / 'weights.pt', map_location='cpu', weights_only=True))
        self.model.eval()

    def transform(self, frame):
        m = self.metadata
        x = frame.loc[:, m['features']].to_numpy(dtype=np.float64)
        x = np.where(np.isnan(x), np.asarray(m['medians']), x)
        return ((x - np.asarray(m['means'])) / np.asarray(m['scales'])).astype(np.float32)

    def predict(self, frame):
        with torch.inference_mode():
            y = self.model(torch.from_numpy(self.transform(frame))).numpy()
        y = y * self.metadata['target_scale'] + self.metadata['target_mean']
        if not np.isfinite(y).all():
            raise ValueError('Non-finite prediction')
        return y
