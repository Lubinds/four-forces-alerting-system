import json
from types import SimpleNamespace


class FakeClaude:
    def __init__(self, output=None, *, text: str | None = None, error: Exception | None = None, stop_reason="end_turn"):
        self.text = text if text is not None else json.dumps(output)
        self.error = error
        self.stop_reason = stop_reason
        self.calls: list[dict] = []
        self.messages = self  # client.messages.create(...)

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return SimpleNamespace(
            content=[SimpleNamespace(type="text", text=self.text)],
            stop_reason=self.stop_reason,
            usage=SimpleNamespace(input_tokens=100, output_tokens=50),
        )
