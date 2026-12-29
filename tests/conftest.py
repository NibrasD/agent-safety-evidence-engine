"""Offline tests may not open a network connection. Only tests/integration may."""

import socket

import pytest


@pytest.fixture(autouse=True)
def _no_network(request, monkeypatch):
    if "integration" in request.path.parts:
        return

    def refuse(self, address, *args, **kwargs):
        raise AssertionError(f"offline test tried to connect to {address!r}")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket.socket, "connect_ex", refuse)
