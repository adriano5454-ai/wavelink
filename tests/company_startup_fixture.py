"""Exercise a freshly provisioned fictional company over loopback HTTPS."""
import argparse
import asyncio
from datetime import datetime, timedelta, timezone
from pathlib import Path
import os
import secrets
import socket
import subprocess
import sys
import tempfile
import threading
import time
import uuid

import uvicorn
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID

HOST = 'company-startup.test'


def tls_files(folder):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    identity = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, HOST)])
    now = datetime.now(timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(identity).issuer_name(identity)
            .public_key(key.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(now - timedelta(minutes=1)).not_valid_after(now + timedelta(hours=1))
            .add_extension(x509.SubjectAlternativeName([x509.DNSName(HOST)]), critical=False)
            .sign(key, hashes.SHA256()))
    certificate, private = folder / 'fixture.crt', folder / 'fixture.key'
    certificate.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    private.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                          serialization.NoEncryption()))
    return str(certificate), str(private)


def run(runtime, baseline, readiness=False):
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    repo = Path(__file__).resolve().parents[1]
    runtime = runtime.resolve(strict=True)
    assert (runtime / 'RELEASE_FILES.json').is_file()
    sys.path[:0] = [str(repo), str(runtime)]
    from deploy.company_provision import prepare_company, read_marker
    from deploy.company_runtime import ActivationService, create_company_app
    from app.hosted_config import HostedSettings
    from app.hosted_storage import PreparedProject

    with tempfile.TemporaryDirectory(prefix='wl-private-startup-') as tmp, socket.socket() as server_socket:
        folder = Path(tmp).resolve()
        server_socket.bind(('127.0.0.1', 0))
        port = server_socket.getsockname()[1]
        origin = f'https://{HOST}:{port}'
        # Reference the packaged branding identity solely to exercise the PT-BR default.
        env = {'WAVELINK_DEPLOYMENT_MODE':'COMPANY', 'COMPANY_ID':'corcovado', 'COMPANY_NAME':'Corcovado',
               'INITIALISE_COMPANY':'YES_FIRST_DEPLOY_ONLY', 'COMPANY_ADMIN_LOGIN':'admin',
               'PUBLIC_URL':origin, 'WAVELINK_MEMBERSHIP_MODE':'OFF', 'WAVELINK_ALERT_EMAIL':'OFF'}
        os.environ.update(env)
        setup, initial, password = (secrets.token_urlsafe(36) for _ in range(3))
        root = folder / 'fixture'
        cfg = prepare_company(root, runtime, {**env, 'COMPANY_SETUP_KEY':setup, 'COMPANY_INITIAL_PASSWORD':initial},
                              app_port=port)
        settings = HostedSettings.from_file(cfg['config'], environ={})
        assert Path(settings.project_dir).resolve() == root / 'project'
        service = ActivationService(PreparedProject(settings), read_marker(root))
        service.complete(setup, {'request_id':str(uuid.uuid4()), 'login_id':'admin', 'temporary_password':initial,
                                 'new_password':password, 'confirm_password':password})
        company = create_company_app(settings, root)
        async def fixture(scope, receive, send):
            if scope['type'] in ('http','websocket'):
                assert scope['client'][0] == '127.0.0.1'
                headers = [(k,v) for k,v in scope['headers'] if k not in (b'x-forwarded-for', b'x-forwarded-proto')]
                scope = {**scope,'headers':[*headers,(b'x-forwarded-for',b'192.0.2.1'),(b'x-forwarded-proto',b'https')]}
            await company(scope, receive, send)
        cert, key = tls_files(folder)
        server = uvicorn.Server(uvicorn.Config(fixture, ssl_certfile=cert, ssl_keyfile=key,
                                                access_log=False, log_level='warning', proxy_headers=False, timeout_graceful_shutdown=2))
        thread = threading.Thread(target=server.run, kwargs={'sockets':[server_socket]}, daemon=True)
        thread.start()
        try:
            for _ in range(150):
                if server.started: break
                if not thread.is_alive(): raise RuntimeError('Fictional company failed to start')
                time.sleep(.1)
            else: raise TimeoutError('Fictional company startup')
            scenario = 'browser_company_readiness.cjs' if readiness else 'browser_company_startup.cjs'
            args = ['node', str(repo / 'tests' / scenario), origin]
            if baseline: args.append('--baseline')
            return subprocess.run(args, env={**os.environ, 'WL_FIXTURE_LOGIN_PASSWORD':password}, timeout=175).returncode
        finally:
            server.should_exit = True
            thread.join(15)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('runtime', type=Path)
    parser.add_argument('--baseline', action='store_true')
    parser.add_argument('--readiness', action='store_true', help='Exercise the fictional private readiness workflow instead of startup recovery')
    args = parser.parse_args()
    sys.exit(run(args.runtime, args.baseline, args.readiness))
