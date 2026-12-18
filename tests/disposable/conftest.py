"""Shared fixtures. No test here calls Claude or needs a key."""

from types import SimpleNamespace

import pytest

from intake.config import load_schema, load_settings


class FakeClient:
    """Returns the given tool inputs in order and records each request.
    None stands for a reply in text instead of a tool call."""

    def __init__(self, *replies):
        self.replies, self.requests = list(replies), []
        self.messages = SimpleNamespace(create=self._create)

    def _create(self, **request):
        self.requests.append(request)
        reply = self.replies.pop(0)
        if reply is None:
            return SimpleNamespace(content=[SimpleNamespace(type="text", text="Hello")])
        return SimpleNamespace(content=[SimpleNamespace(
            type="tool_use", name=request["tools"][0]["name"], input=reply)])


@pytest.fixture
def fake_client():
    return FakeClient


@pytest.fixture
def schema():
    return load_schema()


@pytest.fixture
def settings():
    return load_settings()
