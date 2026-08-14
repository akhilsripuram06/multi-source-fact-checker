from typing import List


class SourcePlanner:
    """
    Plans which sources are relevant to a question.

    The planner returns candidate sources in an initial priority order.
    The agent is responsible for dynamically deciding which source
    to query next based on previous results.
    """

    def plan(self, question: str) -> List[str]:

        question_lower = question.lower()

        candidates = []

        # -----------------------------------------------------
        # General factual source
        # -----------------------------------------------------

        candidates.append("wikipedia")

        # -----------------------------------------------------
        # Independent local-model source
        # -----------------------------------------------------

        candidates.append("ollama")

        # -----------------------------------------------------
        # Structured reference source
        # -----------------------------------------------------

        known_entities = [
            "microsoft",
            "apple",
            "google",
            "amazon",
            "tesla",
            "meta"
        ]

        if any(
            entity in question_lower
            for entity in known_entities
        ):
            candidates.append("reference_csv")

        # Prevent accidental duplicates.
        return list(dict.fromkeys(candidates))