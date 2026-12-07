"""Exercise an actual local uvicorn process over loopback HTTP, then stop it."""
import json
import socket
import subprocess
import sys
import time
from pathlib import Path
import httpx

root = Path(__file__).resolve().parents[1]
with socket.socket() as sock:
    sock.bind(('127.0.0.1', 0))
    port = sock.getsockname()[1]
base = f'http://127.0.0.1:{port}'
(root/'docs').mkdir(exist_ok=True)
log = (root/'docs/local_api.log').open('w', encoding='utf-8')
server = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'neuroage.api:app', '--host', '127.0.0.1', '--port', str(port)], cwd=root, stdout=log, stderr=subprocess.STDOUT)
try:
    with httpx.Client(timeout=5, trust_env=False) as client:
        deadline = time.monotonic()+180
        while True:
            if server.poll() is not None:
                raise RuntimeError('Server exited: see docs/local_api.log')
            try:
                health = client.get(base+'/health')
                if health.status_code == 200:
                    break
            except httpx.TransportError:
                pass
            if time.monotonic() > deadline:
                raise TimeoutError('Server readiness timed out')
            time.sleep(.25)
        payload = json.loads((root/'data/request.json').read_text())
        prediction = client.post(base+'/predict', json=payload)
        assert prediction.status_code == 200
        response = prediction.json()
        assert abs(response['bag']-(response['predicted_brain_age']-payload['actual_age'])) < 1e-6
        del payload['features']['roi_66']
        invalid = client.post(base+'/predict', json=payload)
        assert invalid.status_code == 422
        result = {'transport': 'real loopback HTTP to uvicorn; Windows CPU; not Docker',
                  'health': {'status': health.status_code, 'body': health.json()},
                  'predict': {'status': prediction.status_code, 'body': response},
                  'missing_roi': {'status': invalid.status_code, 'body': invalid.json()}}
        (root/'docs/http_verification.json').write_text(json.dumps(result, indent=2))
        print(json.dumps(result, indent=2))
finally:
    server.terminate()
    server.wait(timeout=15)
    log.close()
