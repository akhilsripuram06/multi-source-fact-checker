from app.evidence import EvidenceValidator


def success_result(answer):
    return {
        "source": "test_source",
        "status": "success",
        "answer": answer,
        "error": None
    }


def test_valid_microsoft_ceo():
    validator = EvidenceValidator()

    result = validator.validate(
        "Who is the CEO of Microsoft?",
        success_result(
            "Satya Nadella is the CEO of Microsoft."
        )
    )

    assert result["status"] == "success"


def test_irrelevant_microsoft_ceo():
    validator = EvidenceValidator()

    result = validator.validate(
        "Who is the CEO of Microsoft?",
        success_result(
            "Microsoft is an American technology company."
        )
    )

    assert result["status"] == "failure"
    assert result["answer"] is None


def test_valid_microsoft_founded():
    validator = EvidenceValidator()

    result = validator.validate(
        "When was Microsoft founded?",
        success_result(
            "Microsoft was founded in 1975."
        )
    )

    assert result["status"] == "success"


def test_different_microsoft_founding_year_is_still_relevant():
    validator = EvidenceValidator()

    result = validator.validate(
        "When was Microsoft founded?",
        success_result(
            "Microsoft was founded in 1985."
        )
    )

    # The validator checks relevance, not factual correctness.
    assert result["status"] == "success"


def test_valid_microsoft_headquarters():
    validator = EvidenceValidator()

    result = validator.validate(
        "Where is Microsoft's headquarters?",
        success_result(
            "Microsoft is headquartered in Redmond, Washington."
        )
    )

    assert result["status"] == "success"


def test_irrelevant_microsoft_headquarters():
    validator = EvidenceValidator()

    result = validator.validate(
        "Where is Microsoft's headquarters?",
        success_result(
            "Microsoft develops Windows and Azure."
        )
    )

    assert result["status"] == "failure"
    assert result["answer"] is None


def test_mars_capital_invalid_evidence():
    validator = EvidenceValidator()

    result = validator.validate(
        "What is the capital of Mars?",
        success_result(
            "The Mars trilogy is a science fiction series "
            "by Kim Stanley Robinson."
        )
    )

    assert result["status"] == "failure"
    assert result["answer"] is None


def test_mars_capital_valid_answer():
    validator = EvidenceValidator()

    result = validator.validate(
        "What is the capital of Mars?",
        success_result(
            "There is no capital of Mars because Mars is a planet."
        )
    )

    assert result["status"] == "success"


def test_moon_president_irrelevant_person():
    validator = EvidenceValidator()

    result = validator.validate(
        "Who is the president of the Moon?",
        success_result(
            "Moon Jae-in was the president of South Korea."
        )
    )

    assert result["status"] == "failure"
    assert result["answer"] is None


def test_moon_president_valid_answer():
    validator = EvidenceValidator()

    result = validator.validate(
        "Who is the president of the Moon?",
        success_result(
            "There is no president of the Moon because "
            "the Moon has no government."
        )
    )

    assert result["status"] == "success"


def test_empty_answer():
    validator = EvidenceValidator()

    result = validator.validate(
        "Who is the CEO of Microsoft?",
        success_result("")
    )

    assert result["status"] == "failure"
    assert result["answer"] is None
    assert result["error"] == "Source returned an empty answer"


def test_existing_failure_is_preserved():
    validator = EvidenceValidator()

    result = {
        "source": "test_source",
        "status": "failure",
        "answer": None,
        "error": "Source unavailable"
    }

    validated = validator.validate(
        "Who is the CEO of Microsoft?",
        result
    )

    assert validated == result


def test_error_like_response_is_rejected():
    validator = EvidenceValidator()

    result = validator.validate(
        "What is Microsoft?",
        success_result("404 Page Not Found")
    )

    assert result["status"] == "failure"
    assert result["answer"] is None
    assert result["error"] == "Source returned an error-like response"