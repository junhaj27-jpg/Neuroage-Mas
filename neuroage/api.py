import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated
import pandas as pd
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, create_model
from .core import FEATURES, Predictor

Number = Annotated[float, Field(strict=True, allow_inf_nan=False, ge=-1e9, le=1e9)]
# Every feature key is required. Explicit null invokes train-fitted median imputation.
FeatureInput = create_model('FeatureInput', __config__=ConfigDict(extra='forbid'),
                            **{name: (Number | None, ...) for name in FEATURES})


class Request(BaseModel):
    model_config = ConfigDict(extra='forbid')
    features: FeatureInput
    actual_age: Annotated[float, Field(strict=True, allow_inf_nan=False, ge=0, le=130)] | None = None


class Response(BaseModel):
    predicted_brain_age: float
    model_version: str
    bag: float | None = None


def create_app(artifact=None):
    @asynccontextmanager
    async def lifespan(app):
        app.state.predictor = Predictor(artifact or os.getenv('MODEL_DIR', 'artifacts/demo/mlp'))
        yield
    app = FastAPI(title='NeuroAge tabular research demo', lifespan=lifespan)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, exc):
        # Avoid echoing non-finite input values into a JSON error body.
        return JSONResponse(status_code=422, content={'detail': [
            {'loc': list(e['loc']), 'type': e['type'], 'msg': e['msg']}
            for e in exc.errors()]})

    @app.get('/health')
    def health():
        return {'status': 'ok', 'model_version': app.state.predictor.metadata['version']}

    @app.post('/predict', response_model=Response, response_model_exclude_none=True)
    def predict(request: Request):
        values = request.features.model_dump()
        prediction = float(app.state.predictor.predict(pd.DataFrame([values], columns=FEATURES))[0])
        return Response(predicted_brain_age=prediction, model_version=app.state.predictor.metadata['version'],
                        bag=None if request.actual_age is None else prediction-request.actual_age)
    return app


app = create_app()
