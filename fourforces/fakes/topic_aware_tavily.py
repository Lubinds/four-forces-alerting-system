from .fake_tavily import FakeTavily
from .fixtures import CASES, tavily_results


class TopicAwareTavily(FakeTavily):
    """Returns the A1 county notice for every topic, and fails for one topic's query."""

    def __init__(self, fail_on: str | None = None, error: Exception | None = None):
        super().__init__(tavily_results(CASES["A1_storm_geography"]))
        self.fail_on, self.fail_error = fail_on, error

    def search(self, query, **kwargs):
        if self.fail_on and self.fail_on in query:
            self.calls.append({"query": query, **kwargs})
            raise self.fail_error
        return super().search(query, **kwargs)
