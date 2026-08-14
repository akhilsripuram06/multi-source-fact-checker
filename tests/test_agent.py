from app.agent import FactCheckingAgent


def test_agent_continues_when_wikipedia_fails(monkeypatch):

    agent = FactCheckingAgent()

    def fake_wikipedia(question):
        return {
            "source": "wikipedia",
            "status": "failure",
            "answer": None,
            "error": "Wikipedia unavailable"
        }

    def fake_ollama(question):
        return {
            "source": "ollama",
            "status": "success",
            "answer": "There is no president of the Moon.",
            "error": None
        }

    monkeypatch.setattr(
        agent.wikipedia,
        "query",
        fake_wikipedia
    )

    monkeypatch.setattr(
        agent.ollama,
        "query",
        fake_ollama
    )

    result = agent.run(
        "Who is the president of the Moon?"
    )

    assert len(result.sources) == 2

    wikipedia = result.sources[0]
    ollama = result.sources[1]

    assert wikipedia.status == "failure"
    assert "unavailable" in wikipedia.error

    assert ollama.status == "success"
    assert "no president" in ollama.answer.lower()


def test_agent_records_source_failure_in_explanation(monkeypatch):

    agent = FactCheckingAgent()

    def fake_wikipedia(question):
        return {
            "source": "wikipedia",
            "status": "failure",
            "answer": None,
            "error": "Timeout"
        }

    def fake_ollama(question):
        return {
            "source": "ollama",
            "status": "success",
            "answer": "There is no president of the Moon.",
            "error": None
        }

    monkeypatch.setattr(
        agent.wikipedia,
        "query",
        fake_wikipedia
    )

    monkeypatch.setattr(
        agent.ollama,
        "query",
        fake_ollama
    )

    result = agent.run(
        "Who is the president of the Moon?"
    )

    assert "wikipedia" in result.explanation
    assert "Timeout" in result.explanation
    assert result.confidence < 1.0


def test_agent_rejects_irrelevant_source(monkeypatch):

    agent = FactCheckingAgent()

    def fake_wikipedia(question):
        return {
            "source": "wikipedia",
            "status": "success",
            "answer": "Moon Jae-in was the president of South Korea.",
            "error": None
        }

    def fake_ollama(question):
        return {
            "source": "ollama",
            "status": "success",
            "answer": "There is no president of the Moon.",
            "error": None
        }

    monkeypatch.setattr(
        agent.wikipedia,
        "query",
        fake_wikipedia
    )

    monkeypatch.setattr(
        agent.ollama,
        "query",
        fake_ollama
    )

    result = agent.run(
        "Who is the president of the Moon?"
    )

    wikipedia = result.sources[0]

    assert wikipedia.status == "failure"
    assert wikipedia.answer is None

    assert result.sources[1].status == "success"


def test_agent_handles_all_sources_failing(monkeypatch):

    agent = FactCheckingAgent()

    def fake_wikipedia(question):
        return {
            "source": "wikipedia",
            "status": "failure",
            "answer": None,
            "error": "Wikipedia unavailable"
        }

    def fake_ollama(question):
        return {
            "source": "ollama",
            "status": "failure",
            "answer": None,
            "error": "Ollama unavailable"
        }

    monkeypatch.setattr(
        agent.wikipedia,
        "query",
        fake_wikipedia
    )

    monkeypatch.setattr(
        agent.ollama,
        "query",
        fake_ollama
    )

    result = agent.run(
        "Who is the president of the Moon?"
    )

    assert result.confidence == 0.0

    assert (
        "Unable to determine an answer"
        in result.answer
    )

    assert len(result.sources) == 2


def test_agent_detects_conflicting_evidence(monkeypatch):

    agent = FactCheckingAgent()

    def fake_wikipedia(question):
        return {
            "source": "wikipedia",
            "status": "success",
            "answer": "Phil Spencer",
            "error": None
        }

    def fake_ollama(question):
        return {
            "source": "ollama",
            "status": "success",
            "answer": "Satya Nadella.",
            "error": None
        }

    def fake_csv(entity, attribute):
        return {
            "source": "reference_csv",
            "status": "success",
            "answer": "Satya Nadella",
            "error": None
        }

    monkeypatch.setattr(
        agent.wikipedia,
        "query",
        fake_wikipedia
    )

    monkeypatch.setattr(
        agent.ollama,
        "query",
        fake_ollama
    )

    monkeypatch.setattr(
        agent.csv,
        "query",
        fake_csv
    )

    result = agent.run(
        "Who is the CEO of Microsoft?"
    )

    assert len(result.sources) == 3

    assert result.confidence < 1.0

    assert (
        "disagreed" in result.explanation.lower()
        or "conflict" in result.explanation.lower()
    )
