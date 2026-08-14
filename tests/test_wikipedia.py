import requests

from app.sources.wikipedia import WikipediaSource


class FakeResponse:
    def __init__(self, status_code=200, data=None):
        self.status_code = status_code
        self._data = data

    def json(self):
        return self._data


def test_wikipedia_success(monkeypatch):
    source = WikipediaSource()

    def fake_get(url, **kwargs):
        if "w/api.php" in url:
            return FakeResponse(
                200,
                {
                    "query": {
                        "search": [
                            {
                                "title": "Microsoft",
                                "snippet": (
                                    "Microsoft is an American "
                                    "technology company."
                                )
                            }
                        ]
                    }
                }
            )

        return FakeResponse(
            200,
            {
                "extract": (
                    "Microsoft Corporation is headquartered "
                    "in Redmond, Washington."
                )
            }
        )

    monkeypatch.setattr(requests, "get", fake_get)

    result = source.query(
        "Where is Microsoft's headquarters?"
    )

    assert result["source"] == "wikipedia"
    assert result["status"] == "success"
    assert "Redmond" in result["answer"]
    assert result["error"] is None


def test_wikipedia_search_http_error(monkeypatch):
    source = WikipediaSource()

    def fake_get(url, **kwargs):
        return FakeResponse(500, {})

    monkeypatch.setattr(requests, "get", fake_get)

    result = source.query(
        "Who is the CEO of Microsoft?"
    )

    assert result["status"] == "failure"
    assert "HTTP 500" in result["error"]


def test_wikipedia_no_search_results(monkeypatch):
    source = WikipediaSource()

    def fake_get(url, **kwargs):
        return FakeResponse(
            200,
            {
                "query": {
                    "search": []
                }
            }
        )

    monkeypatch.setattr(requests, "get", fake_get)

    result = source.query(
        "Some completely unknown question"
    )

    assert result["status"] == "failure"
    assert result["error"] == (
        "Wikipedia returned no search results"
    )


def test_wikipedia_malformed_search_response(monkeypatch):
    source = WikipediaSource()

    def fake_get(url, **kwargs):
        return FakeResponse(200, [])

    monkeypatch.setattr(requests, "get", fake_get)

    result = source.query(
        "Who is the CEO of Microsoft?"
    )

    assert result["status"] == "failure"
    assert result["error"] == (
        "Malformed Wikipedia search response"
    )


def test_wikipedia_empty_summary(monkeypatch):
    source = WikipediaSource()

    def fake_get(url, **kwargs):
        if "w/api.php" in url:
            return FakeResponse(
                200,
                {
                    "query": {
                        "search": [
                            {
                                "title": "Microsoft",
                                "snippet": "Microsoft company"
                            }
                        ]
                    }
                }
            )

        return FakeResponse(
            200,
            {
                "extract": ""
            }
        )

    monkeypatch.setattr(requests, "get", fake_get)

    result = source.query(
        "What is Microsoft?"
    )

    assert result["status"] == "failure"
    assert result["error"] == (
        "Wikipedia returned an empty result"
    )


def test_wikipedia_summary_http_error(monkeypatch):
    source = WikipediaSource()

    def fake_get(url, **kwargs):
        if "w/api.php" in url:
            return FakeResponse(
                200,
                {
                    "query": {
                        "search": [
                            {
                                "title": "Microsoft",
                                "snippet": "Microsoft company"
                            }
                        ]
                    }
                }
            )

        return FakeResponse(404, {})

    monkeypatch.setattr(requests, "get", fake_get)

    result = source.query(
        "What is Microsoft?"
    )

    assert result["status"] == "failure"
    assert "HTTP 404" in result["error"]


def test_wikipedia_timeout(monkeypatch):
    source = WikipediaSource()

    def fake_get(url, **kwargs):
        raise requests.exceptions.Timeout()

    monkeypatch.setattr(requests, "get", fake_get)

    result = source.query(
        "Who is the CEO of Microsoft?"
    )

    assert result["status"] == "failure"
    assert result["error"] == (
        "Wikipedia request timed out"
    )


def test_wikipedia_connection_error(monkeypatch):
    source = WikipediaSource()

    def fake_get(url, **kwargs):
        raise requests.exceptions.ConnectionError()

    monkeypatch.setattr(requests, "get", fake_get)

    result = source.query(
        "Who is the CEO of Microsoft?"
    )

    assert result["status"] == "failure"
    assert result["error"] == (
        "Wikipedia is unavailable"
    )


def test_wikipedia_invalid_json(monkeypatch):
    source = WikipediaSource()

    def fake_get(url, **kwargs):
        response = FakeResponse(200)

        def invalid_json():
            raise ValueError()

        response.json = invalid_json
        return response

    monkeypatch.setattr(requests, "get", fake_get)

    result = source.query(
        "Who is the CEO of Microsoft?"
    )

    assert result["status"] == "failure"
    assert result["error"] == (
        "Wikipedia returned invalid JSON"
    )


def test_wikipedia_relevant_result_selection():
    source = WikipediaSource()

    results = [
        {
            "title": "Microsoft",
            "snippet": (
                "Microsoft is an American technology company."
            )
        },
        {
            "title": "Satya Nadella",
            "snippet": (
                "Satya Nadella is the CEO of Microsoft."
            )
        }
    ]

    result = source._select_best_result(
        "Who is the CEO of Microsoft?",
        results
    )

    assert result is not None
    assert result["title"] == "Satya Nadella"


def test_wikipedia_no_relevant_result():
    source = WikipediaSource()

    results = [
        {
            "title": "Completely unrelated topic",
            "snippet": "Nothing relevant here."
        }
    ]

    result = source._select_best_result(
        "Who is the CEO of Microsoft?",
        results
    )

    assert result is None
