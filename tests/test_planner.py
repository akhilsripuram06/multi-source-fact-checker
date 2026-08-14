from app.planner import SourcePlanner


def test_microsoft_ceo_uses_all_relevant_sources():
    planner = SourcePlanner()

    sources = planner.plan(
        "Who is the CEO of Microsoft?"
    )

    assert "wikipedia" in sources
    assert "ollama" in sources
    assert "reference_csv" in sources


def test_microsoft_founded_uses_all_relevant_sources():
    planner = SourcePlanner()

    sources = planner.plan(
        "When was Microsoft founded?"
    )

    assert "wikipedia" in sources
    assert "ollama" in sources
    assert "reference_csv" in sources


def test_microsoft_headquarters_uses_all_relevant_sources():
    planner = SourcePlanner()

    sources = planner.plan(
        "Where is Microsoft's headquarters?"
    )

    assert "wikipedia" in sources
    assert "ollama" in sources
    assert "reference_csv" in sources


def test_mars_question_does_not_use_reference_csv():
    planner = SourcePlanner()

    sources = planner.plan(
        "What is the capital of Mars?"
    )

    assert "wikipedia" in sources
    assert "ollama" in sources
    assert "reference_csv" not in sources


def test_sources_are_returned_as_list():
    planner = SourcePlanner()

    sources = planner.plan(
        "Who is the CEO of Microsoft?"
    )

    assert isinstance(sources, list)


def test_no_duplicate_sources():
    planner = SourcePlanner()

    sources = planner.plan(
        "Who is the CEO of Microsoft?"
    )

    assert len(sources) == len(set(sources))
