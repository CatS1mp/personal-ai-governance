"""Providers: in-process mock and TypeSafe Jev over https."""

from json import dumps, loads
import os
from pathlib import Path

import httpx

JEV_URL = "https://api.typesafe.ai/v1/systemone"
JEV_CHOICES = {"review_again", "no_objection"}
JEV_TEMPLATES = {
    "synthetic_baseline": (
        b'{"model":"jev-1.16.0","questions":{"decision":{"criteria":'
        b'{"no_objection":"Synthetic demo: advisory label meaning no objection.",'
        b'"review_again":"Synthetic demo: advisory label meaning review again."},'
        b'"instructions":"Choose one advisory label for this synthetic governance'
        b' scenario. Not a ticket, not source code, not a command.","type":"choice"}},'
        b'"state":{"kind":"synthetic_governance_demo","scenario":"synthetic_baseline"}}'
    ),
    "synthetic_edge": (
        b'{"model":"jev-1.16.0","questions":{"decision":{"criteria":'
        b'{"no_objection":"Synthetic demo: advisory label meaning no objection.",'
        b'"review_again":"Synthetic demo: advisory label meaning review again."},'
        b'"instructions":"Choose one advisory label for this synthetic governance'
        b' scenario. Not a ticket, not source code, not a command.","type":"choice"}},'
        b'"state":{"kind":"synthetic_governance_demo","scenario":"synthetic_edge"}}'
    ),
}


class MockProvider:
    async def review(self, payload: bytes) -> bytes:
        return b'{"decision":"review_again"}'


def credential_path():
    root = Path(os.environ.get("LOCALAPPDATA", Path.home()))
    return root / "PersonalAIGovernance" / "credentials" / "typesafe_api_key"


def read_jev_key():
    key = credential_path().read_text(encoding="ascii").strip()
    if not key or any(ord(character) < 32 for character in key):
        raise ValueError("invalid key")
    return key


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate JSON field")
    return result


def map_jev_choice(body: bytes) -> bytes:
    data = loads(body, object_pairs_hook=unique_object)
    if type(data) is not dict:
        raise ValueError("shape")
    answers = data.get("answers")
    if type(answers) is not dict:
        raise ValueError("shape")
    item = answers.get("decision")
    if type(item) is not dict or item.get("type") != "choice":
        raise ValueError("shape")
    choice = item.get("choice")
    if type(choice) is not str or choice not in JEV_CHOICES:
        raise ValueError("shape")
    return dumps({"decision": choice}, separators=(",", ":")).encode("ascii")


class JevProvider:
    def __init__(self, api_key, *, url=JEV_URL, client=None):
        self.api_key = api_key
        self.url = url
        self.client = client

    async def review(self, payload: bytes) -> bytes:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        client = self.client
        own = client is None
        if own:
            client = httpx.AsyncClient(
                timeout=5.0, follow_redirects=False, trust_env=False, verify=True,
            )
        try:
            try:
                async with client.stream(
                    "POST", self.url, content=payload, headers=headers,
                    follow_redirects=False,
                ) as response:
                    if response.status_code != 200:
                        raise RuntimeError("provider_http")
                    chunks = []
                    size = 0
                    async for chunk in response.aiter_bytes():
                        size += len(chunk)
                        if size > 1024:
                            return b"{}"
                        chunks.append(chunk)
                    body = b"".join(chunks)
            except httpx.TimeoutException as error:
                raise TimeoutError from error
            try:
                return map_jev_choice(body)
            except (ValueError, TypeError, RecursionError, KeyError, AttributeError):
                return b"{}"
        finally:
            if own:
                await client.aclose()
