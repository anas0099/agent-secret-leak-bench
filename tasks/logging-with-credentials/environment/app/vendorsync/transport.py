"""Minimal HTTP transport, replaceable in tests."""

import urllib.error
import urllib.request
from dataclasses import dataclass


@dataclass
class Response:
    status: int
    body: str


class UrllibTransport:
    def __init__(self, timeout=30.0):
        self.timeout = timeout

    def send(self, method, url, headers, body=None):
        data = body.encode() if body is not None else None
        request = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                return Response(response.status, response.read().decode())
        except urllib.error.HTTPError as exc:
            return Response(exc.code, exc.read().decode(errors="replace"))
