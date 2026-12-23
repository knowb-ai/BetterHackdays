"""Read from the network with a second try when a connection drops."""

from __future__ import annotations

import http.client
import io
import urllib.error
import urllib.request

ATTEMPTS = 2


def open_read(request: urllib.request.Request, *, timeout: float) -> io.BytesIO:
    """Read a whole answer. Only for GET, because a repeated change could happen twice.

    The tries share `timeout`, so a caller does not wait longer than before. A lost
    connection is always raised as URLError, which every caller already handles.
    """
    if request.get_method() != "GET":
        raise ValueError("open_read only repeats GET requests")
    for attempt in range(1, ATTEMPTS + 1):
        try:
            with urllib.request.urlopen(request, timeout=timeout / ATTEMPTS) as response:
                return io.BytesIO(response.read())
        except urllib.error.HTTPError as exc:
            if exc.code < 500 or attempt == ATTEMPTS:
                raise
            exc.close()
        except (OSError, http.client.HTTPException) as exc:
            if attempt == ATTEMPTS:
                raise exc if isinstance(exc, urllib.error.URLError) else urllib.error.URLError(exc) from exc
    raise AssertionError("unreachable")
