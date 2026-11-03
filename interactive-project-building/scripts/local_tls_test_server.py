"""Reusable local self-signed-cert TLS server for SSL probe tests.

Use this when you need to test an SSL/TLS checker against a server you
control: a checker that inspects certificate expiry, parses issuer/subject,
or validates the days-until-expiry computation. You don't want to hit
real production hosts in unit tests — too flaky, too slow, expiry dates
move.

## What this script provides

- `generate_self_signed_cert(days_valid, cn, in_the_past)` — produce a
  (cert_pem, key_pem) pair with whatever expiry you want. Pass
  `in_the_past=True` and `days_valid=-3` for an "already expired" cert.
- `LocalTlsServer` — a tiny TLS server that accepts one connection per
  client, serves the configured cert, and runs in a daemon thread.
- Pytest fixtures (`long_lived_cert_server`, `expiring_cert_server`,
  `expired_cert_server`) — drop into any `conftest.py` to get a working
  local TLS endpoint during a test.

## How to adapt for your project

1. Copy this file into your test tree (e.g. `tests/_tls_fixture.py`).
2. In your test file or `conftest.py`:
   ```python
   from tests._tls_fixture import (
       LocalTlsServer, generate_self_signed_cert,
       long_lived_cert_server, expiring_cert_server, expired_cert_server,
   )
   ```
3. Use the fixtures to get a `LocalTlsServer` with `server.host` and
   `server.port`, then point your SSL checker at them:
   ```python
   def test_healthy(long_lived_cert_server):
       svc = MyService(host=long_lived_cert_server.host,
                       port=long_lived_cert_server.port,
                       ...)
       result = await my_check(svc)
       assert result.status == Status.UP
   ```

## Why this design

- **Self-contained, no files on disk required for the cert** — the
  `_LocalTlsServer` writes the cert/key to NamedTemporaryFile internally
  so `ssl.SSLContext.load_cert_chain()` has a path. (This is a stdlib
  limitation: load_cert_chain takes paths, not PEM strings.)
- **OS-assigned port (`bind(('127.0.0.1', 0))`)** — no flaky test
  collisions, no port-management boilerplate.
- **Daemon thread with explicit teardown** — `server.stop()` joins
  the thread so pytest doesn't hang on listener threads at session exit.
- **`in_the_past` flag for expired certs** — `cryptography` rejects
  `not_valid_after < not_valid_before`, so for "already expired" you
  must set both dates in the past.
"""

from __future__ import annotations

import socket
import ssl
import tempfile
import threading
import time
from datetime import datetime, timedelta, timezone


# ---------------------------------------------------------------------------
# Cert generation
# ---------------------------------------------------------------------------


def generate_self_signed_cert(
    days_valid: int = 365,
    cn: str = "localhost",
    in_the_past: bool = False,
) -> tuple[bytes, bytes]:
    """Generate a self-signed cert + key pair.

    Returns ``(cert_pem, key_pem)``. When ``in_the_past=True``, both
    ``not_valid_before`` and ``not_valid_after`` are placed in the past
    (needed for testing "already expired" scenarios — ``cryptography``
    rejects ``not_valid_after < not_valid_before``).
    """
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import NameOID

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, cn)])
    now = datetime.now(timezone.utc)
    if in_the_past:
        not_before = now - timedelta(days=abs(days_valid) + 10)
        not_after = now + timedelta(days=days_valid)
    else:
        not_before = now - timedelta(minutes=5)
        not_after = now + timedelta(days=days_valid)

    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(not_before)
        .not_valid_after(not_after)
        .add_extension(
            x509.SubjectAlternativeName([x509.DNSName(cn)]),
            critical=False,
        )
        .sign(key, hashes.SHA256())
    )
    cert_pem = cert.public_bytes(serialization.Encoding.PEM)
    key_pem = key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.TraditionalOpenSSL,
        encryption_algorithm=serialization.NoEncryption(),
    )
    return cert_pem, key_pem


# ---------------------------------------------------------------------------
# TLS server
# ---------------------------------------------------------------------------


class LocalTlsServer:
    """Tiny TLS server. Accepts connections, serves one cert, runs in a thread.

    Usage:
        cert_pem, key_pem = generate_self_signed_cert(days_valid=365)
        server = LocalTlsServer(cert_pem, key_pem)
        server.start()
        try:
            # server.host == '127.0.0.1'
            # server.port == <os-assigned>
            do_your_test(server.host, server.port)
        finally:
            server.stop()
    """

    def __init__(self, cert_pem: bytes, key_pem: bytes):
        self.cert_pem = cert_pem
        self.key_pem = key_pem
        self.host = "127.0.0.1"
        self.port = 0
        self._sock: socket.socket | None = None
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()

    def start(self) -> None:
        cert_file = tempfile.NamedTemporaryFile(delete=False, suffix=".pem")
        cert_file.write(self.cert_pem)
        cert_file.close()
        key_file = tempfile.NamedTemporaryFile(delete=False, suffix=".pem")
        key_file.write(self.key_pem)
        key_file.close()

        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(cert_file.name, key_file.name)

        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind((self.host, 0))
        sock.listen(8)
        self.port = sock.getsockname()[1]
        self._sock = sock
        self._ctx = ctx
        self._thread = threading.Thread(target=self._serve, daemon=True)
        self._thread.start()
        time.sleep(0.05)  # let the thread enter accept()

    def stop(self) -> None:
        self._stop.set()
        if self._sock is not None:
            try:
                self._sock.close()
            except OSError:
                pass
        if self._thread is not None:
            self._thread.join(timeout=2)

    def _serve(self) -> None:
        assert self._sock is not None
        self._sock.settimeout(2.0)
        try:
            while not self._stop.is_set():
                try:
                    client, _ = self._sock.accept()
                except (socket.timeout, OSError):
                    return
                try:
                    tls = self._ctx.wrap_socket(client, server_side=True)
                    try:
                        tls.recv(1024)
                    finally:
                        tls.close()
                except (ssl.SSLError, OSError):
                    pass
        except Exception:
            return


# ---------------------------------------------------------------------------
# Pytest fixtures (drop into conftest.py if you want them auto-discovered)
# ---------------------------------------------------------------------------


def _make_fixture(days_valid: int, in_the_past: bool = False):
    """Factory so fixture functions can stay tiny."""
    def _fixture():
        cert_pem, key_pem = generate_self_signed_cert(
            days_valid=days_valid, in_the_past=in_the_past
        )
        server = LocalTlsServer(cert_pem, key_pem)
        server.start()
        try:
            yield server
        finally:
            server.stop()
    return _fixture


# Usage in conftest.py:
#
#   from tests._tls_fixture import _make_fixture
#   long_lived_cert_server = pytest.fixture(_make_fixture(365))
#   expiring_cert_server    = pytest.fixture(_make_fixture(7))
#   expired_cert_server     = pytest.fixture(_make_fixture(-3, in_the_past=True))


if __name__ == "__main__":  # pragma: no cover - manual smoke test
    cert_pem, key_pem = generate_self_signed_cert(days_valid=30)
    server = LocalTlsServer(cert_pem, key_pem)
    server.start()
    print(f"TLS server up at {server.host}:{server.port}")
    print("Hit it with: openssl s_client -connect 127.0.0.1:{port}")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        server.stop()