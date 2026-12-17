"""In-process provider for the synthetic demo."""


class MockProvider:
    async def review(self, payload: bytes) -> bytes:
        return b'{"decision":"review_again"}'
