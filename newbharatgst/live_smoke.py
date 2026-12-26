"""Two isolated API-to-worker checks. Run explicitly; uses configured providers."""
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import time
from fastapi.testclient import TestClient
from gst_rag.api import create_app
from gst_rag.auth import Settings, PASSWORDS
from gst_rag.store import Store


def main():
    records = []
    with tempfile.TemporaryDirectory() as directory:
        settings = replace(Settings.local(), db_path=Path(directory)/'smoke.sqlite',
                           retriever='hybrid_local', worker_enabled=False,
                           upload_worker_enabled=False, notification_sync_enabled=False)
        store = Store(settings.db_path)
        app = create_app(settings, store)
        with TestClient(app) as client:
            for plan in ('plus', 'pro'):
                store.create_user(plan, PASSWORDS.hash('isolated-smoke-password'), plan)
                token = client.post('/auth/token', json={'username':plan,'password':'isolated-smoke-password'}).json()['access_token']
                headers = {'Authorization':'Bearer '+token}
                started=time.perf_counter()
                submitted=client.post('/queries', headers=headers, json={'question':'What is composite supply?'}).json()
                app.state.worker.run_once()
                released=client.get('/queries/'+submitted['id'],headers=headers).json()
                private=json.loads(store.query(submitted['id'])['private_packet'] or '{}')
                records.append({'plan':plan,'seconds':round(time.perf_counter()-started,3),
                                'status':released['status'],'timings':private.get('timings',{}),
                                'generation':private.get('generation'),
                                'review_reasons':private.get('review_reasons',[]),
                                'source_types':sorted({c['source_type'] for c in private.get('citations',[])})})
    Path('tmp/rebuild-live-smoke.json').write_text(json.dumps(records,indent=2))
    print(json.dumps(records,indent=2))


if __name__ == '__main__':
    main()
