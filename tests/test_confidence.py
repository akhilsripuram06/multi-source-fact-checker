from app.confidence import ConfidenceCalculator


def test_all_sources_agree():
    calculator = ConfidenceCalculator()

    results = [
        {
            "source": "wikipedia",
            "status": "success",
            "answer": "Satya Nadella",
            "error": None
        },
        {
            "source": "ollama",
            "status": "success",
            "answer": "Satya Nadella.",
            "error": None
        },
        {
            "source": "reference_csv",
            "status": "success",
            "answer": "Satya Nadella",
            "error": None
        }
    ]

    result = calculator.calculate(results)

    assert result["score"] == 1.0
    assert result["level"] == "high"
    assert "3 of 3 sources succeeded" in result["reason"]
    assert "Agreement score: 1.00" in result["reason"]


def test_one_source_fails():
    calculator = ConfidenceCalculator()

    results = [
        {
            "source": "wikipedia",
            "status": "failure",
            "answer": None,
            "error": "Wikipedia unavailable"
        },
        {
            "source": "ollama",
            "status": "success",
            "answer": "Satya Nadella",
            "error": None
        },
        {
            "source": "reference_csv",
            "status": "success",
            "answer": "Satya Nadella",
            "error": None
        }
    ]

    result = calculator.calculate(results)

    assert result["score"] == 0.79
    assert result["level"] == "medium"
    assert "2 of 3 sources succeeded" in result["reason"]
    assert "1 failed" in result["reason"]
    assert "Agreement score: 1.00" in result["reason"]


def test_conflicting_sources():
    calculator = ConfidenceCalculator()

    results = [
        {
            "source": "wikipedia",
            "status": "success",
            "answer": "Phil Spencer",
            "error": None
        },
        {
            "source": "ollama",
            "status": "success",
            "answer": "Satya Nadella",
            "error": None
        },
        {
            "source": "reference_csv",
            "status": "success",
            "answer": "Satya Nadella",
            "error": None
        }
    ]

    result = calculator.calculate(results)

    assert result["score"] == 0.73
    assert result["level"] == "medium"
    assert "3 of 3 sources succeeded" in result["reason"]
    assert "Agreement score: 0.33" in result["reason"]


def test_all_sources_fail():
    calculator = ConfidenceCalculator()

    results = [
        {
            "source": "wikipedia",
            "status": "failure",
            "answer": None,
            "error": "Wikipedia unavailable"
        },
        {
            "source": "ollama",
            "status": "failure",
            "answer": None,
            "error": "Ollama unavailable"
        }
    ]

    result = calculator.calculate(results)

    assert result["score"] == 0.0
    assert result["level"] == "very_low"
    assert result["reason"] == "All sources failed."


def test_no_sources():
    calculator = ConfidenceCalculator()

    result = calculator.calculate([])

    assert result["score"] == 0.0
    assert result["level"] == "very_low"
    assert result["reason"] == "No sources were available."


def test_equivalent_answers_agree():
    calculator = ConfidenceCalculator()

    results = [
        {
            "source": "ollama",
            "status": "success",
            "answer": "Satya Nadella, who took over in 2014.",
            "error": None
        },
        {
            "source": "reference_csv",
            "status": "success",
            "answer": "Satya Nadella",
            "error": None
        }
    ]

    result = calculator.calculate(results)

    assert result["score"] == 1.0
    assert result["level"] == "high"
