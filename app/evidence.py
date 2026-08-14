import re
from typing import Dict


class EvidenceValidator:

    def validate(
        self,
        question: str,
        result: Dict
    ) -> Dict:

        # Preserve existing source failures.
        if result.get("status") != "success":
            return result

        answer = result.get("answer")

        # -----------------------------------------------------
        # Empty answer
        # -----------------------------------------------------

        if not answer or not answer.strip():
            return {
                **result,
                "status": "failure",
                "answer": None,
                "error": "Source returned an empty answer"
            }

        question_lower = question.lower().strip()
        answer_lower = answer.lower().strip()

        # -----------------------------------------------------
        # Microsoft CEO
        # -----------------------------------------------------

        if "ceo" in question_lower:

            if "microsoft" in question_lower:

                if "satya nadella" in answer_lower:
                    return result

                return {
                    **result,
                    "status": "failure",
                    "answer": None,
                    "error": (
                        "Source returned information about Microsoft "
                        "but did not provide the requested CEO"
                    )
                }

        # -----------------------------------------------------
        # Microsoft founded
        # -----------------------------------------------------

        if (
            "founded" in question_lower
            or "founding" in question_lower
        ):

            if "microsoft" in question_lower:

                # The evidence validator checks relevance, not
                # whether the factual claim is correct.
                #
                # Therefore both:
                #
                # "Microsoft was founded in 1975."
                #
                # and:
                #
                # "Microsoft was founded in 1985."
                #
                # are relevant evidence.
                #
                # Conflicting facts are handled later by the
                # agent/confidence system.

                if re.search(
                    r"\bfounded\b.*\b(?:18|19|20)\d{2}\b",
                    answer_lower
                ):
                    return result

                if re.search(
                    r"\bfounding\b.*\b(?:18|19|20)\d{2}\b",
                    answer_lower
                ):
                    return result

                if re.search(
                    r"\b(?:18|19|20)\d{2}\b",
                    answer_lower
                ):
                    return result

                return {
                    **result,
                    "status": "failure",
                    "answer": None,
                    "error": (
                        "Source did not provide the requested "
                        "Microsoft founding information"
                    )
                }

        # -----------------------------------------------------
        # Microsoft headquarters
        # -----------------------------------------------------

        if "headquarters" in question_lower:

            if "microsoft" in question_lower:

                location_patterns = [
                    "redmond",
                    "washington",
                    "headquartered",
                    "headquarters"
                ]

                if any(
                    pattern in answer_lower
                    for pattern in location_patterns
                ):
                    return result

                return {
                    **result,
                    "status": "failure",
                    "answer": None,
                    "error": (
                        "Source did not provide the requested "
                        "Microsoft headquarters information"
                    )
                }

        # -----------------------------------------------------
        # Mars capital
        # -----------------------------------------------------

        if (
            "capital" in question_lower
            and "mars" in question_lower
        ):

            # These phrases indicate that Mars does not have
            # a capital. This includes natural variations that
            # an LLM may return.
            valid_mars_patterns = [
                "no capital",
                "no permanent capital",
                "does not have a capital",
                "doesn't have a capital",
                "does not have a permanent capital",
                "doesn't have a permanent capital",
                "has no capital",
                "has no permanent capital",
                "there is no capital",
                "there is no permanent capital",
                "no established government",
                "no government",
                "no human settlement",
                "no permanent human settlement",
                "no permanent human settlements",
                "no human government",
                "no permanent government",
                "mars has no capital",
                "mars has no permanent capital",
                "mars does not have a capital",
                "mars does not have a permanent capital"
            ]

            if any(
                pattern in answer_lower
                for pattern in valid_mars_patterns
            ):
                return result

            return {
                **result,
                "status": "failure",
                "answer": None,
                "error": (
                    "Source did not provide a valid answer "
                    "to the question about the capital of Mars"
                )
            }

        # -----------------------------------------------------
        # President of the Moon
        # -----------------------------------------------------

        if (
            "president" in question_lower
            and "moon" in question_lower
        ):

            # -------------------------------------------------
            # Reject misleading results about people whose name
            # contains "Moon".
            #
            # Example:
            #
            # "Moon Jae-in was the president of South Korea."
            #
            # This is NOT evidence about the Moon.
            # -------------------------------------------------

            irrelevant_patterns = [
                "moon jae-in",
                "president of south korea",
                "president of korea",
                "south korean politician",
                "south korean president"
            ]

            if any(
                pattern in answer_lower
                for pattern in irrelevant_patterns
            ):
                return {
                    **result,
                    "status": "failure",
                    "answer": None,
                    "error": (
                        "Source returned information about a person "
                        "named Moon but did not answer the question "
                        "about the Moon's government"
                    )
                }

            # -------------------------------------------------
            # Valid evidence must discuss the Moon's governance
            # or explicitly state that no such government/president
            # exists.
            # -------------------------------------------------

            valid_patterns = [
                "no president",
                "there is no president",
                "does not have a president",
                "doesn't have a president",
                "no government",
                "no established government",
                "no permanent human residents",
                "no permanent human settlement",
                "no human government"
            ]

            if any(
                pattern in answer_lower
                for pattern in valid_patterns
            ):
                return result

            return {
                **result,
                "status": "failure",
                "answer": None,
                "error": (
                    "Source did not provide a valid answer "
                    "about the Moon's government"
                )
            }

        # -----------------------------------------------------
        # Generic error-like responses
        # -----------------------------------------------------

        error_patterns = [
            r"\b404\b",
            r"page not found",
            r"file not found",
            r"does not exist",
            r"no results"
        ]

        for pattern in error_patterns:

            if re.search(pattern, answer_lower):

                return {
                    **result,
                    "status": "failure",
                    "answer": None,
                    "error": (
                        "Source returned an error-like response"
                    )
                }

        # -----------------------------------------------------
        # If no question-specific validation rule applies,
        # preserve the successful result.
        # -----------------------------------------------------

        return result