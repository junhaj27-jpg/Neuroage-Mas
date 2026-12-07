import os
import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated
import pandas as pd
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, create_model
from .core import FEATURES, Predictor
from .database import Catalog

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


def create_app(artifact=None, database=None):
    @asynccontextmanager
    async def lifespan(app):
        app.state.predictor = Predictor(artifact or os.getenv('MODEL_DIR', 'artifacts/demo/mlp'))
        db_path = database or os.getenv('NEUROAGE_DB')
        app.state.catalog = Catalog(db_path) if db_path else None
        if app.state.catalog:
            app.state.artifact_id = app.state.catalog.register_artifact(app.state.predictor.metadata)
        yield
    app = FastAPI(title='NeuroAge tabular research demo', lifespan=lifespan)

    @app.middleware('http')
    async def record_inference(request, call_next):
        start = time.perf_counter()
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            return response
        finally:
            if request.method == 'POST' and request.url.path == '/predict' and app.state.catalog:
                # Run SQLite I/O off the event loop. Bodies, age, BAG, predictions,
                # IPs and error details are never copied to the database.
                from starlette.concurrency import run_in_threadpool
                try:
                    await run_in_threadpool(app.state.catalog.log_inference, app.state.artifact_id,
                                            status, (time.perf_counter()-start)*1000)
                except Exception:
                    logging.getLogger(__name__).exception('Inference telemetry write failed')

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
