# Chooses the AI server for ProjectMate.
# Checks remote settings and allows safe local fallback.

"""Explicit opt-in remote inference; local fallback on connection failures."""
import os
from urllib.parse import urlsplit
from urllib.request import Request, urlopen, build_opener, HTTPRedirectHandler
from urllib.error import URLError, HTTPError
LOCAL = 'http://127.0.0.1:8080/v1'


class NoRedirect(HTTPRedirectHandler):

    def redirect_request(self, *args, **kwargs):
        # Handle redirect request.
        return None


def endpoints():
    # Validate settings and return the allowed AI endpoints.
    local = os.getenv('PROJECTMATE_URL', LOCAL).rstrip('/')
    remote = os.getenv('PROJECTMATE_REMOTE_URL', '').rstrip('/')
    if not remote:
        return [(local, False)]
    p = urlsplit(remote)
    if p.username or p.password or p.query or p.fragment or (not p.hostname) or (not p.path.endswith('/v1')) or (not (p.scheme == 'https' or (p.scheme == 'http' and p.hostname in ('127.0.0.1', 'localhost')))):
        raise ValueError('Remote endpoint must be HTTPS or a loopback tunnel, ending in /v1.')
    if not os.getenv('PROJECTMATE_REMOTE_KEY'):
        raise ValueError('Remote API key required.')
    if os.getenv('PROJECTMATE_REMOTE_CONSENT') != 'yes':
        raise ValueError('Remote inference requires explicit data-sharing consent.')
    return [(remote, True), (local, False)]


def remote_open(req, timeout):
    # Open a remote request using its API key.
    req.add_header('Authorization', 'Bearer ' + os.environ['PROJECTMATE_REMOTE_KEY'])
    return build_opener(NoRedirect()).open(req, timeout=timeout)


def retryable(exc):
    # Check whether a connection error allows a retry.
    if isinstance(exc, HTTPError):
        return exc.code in (408, 429, 502, 503, 504)
    return isinstance(exc, (URLError, TimeoutError, ConnectionError))
