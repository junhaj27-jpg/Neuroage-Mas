"""Generate an explicitly synthetic, redistributable integration fixture."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from .core import FEATURES


def generate(path='data/synthetic.csv'):
    rng = np.random.default_rng(42)
    rows = []
    for participant in range(240):
        baseline = rng.uniform(35, 85)
        sex = int(rng.integers(0, 2))
        anatomy = rng.normal(0, 35, 66)
        for visit in range(2):
            age = baseline + visit
            values = [sex, rng.normal(26, 4), rng.normal(125 + .25*(age-60), 12), rng.normal(80, 8)]
            values += (1100 - np.linspace(2, 5, 66)*age + anatomy + rng.normal(0, 18, 66)).tolist()
            values = np.asarray(values, dtype=float)
            values[rng.random(len(values)) < .025] = np.nan
            rows.append(dict(participant_id=f'SYN-{participant:04}', visit=visit, age=age,
                             **dict(zip(FEATURES, values))))
    frame = pd.DataFrame(rows)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False)
    example = frame.iloc[0][FEATURES].to_dict()
    example = {k: None if pd.isna(v) else float(v) for k, v in example.items()}
    Path(path).with_name('request.json').write_text(json.dumps({'features': example, 'actual_age': float(frame.iloc[0].age)}, indent=2))


if __name__ == '__main__':
    generate()
