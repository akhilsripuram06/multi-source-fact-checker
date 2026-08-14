import re
from typing import List, Dict


class ConfidenceCalculator:

    def calculate(self, results: List[Dict]) -> Dict:
        successful = [
            result
            for result in results
            if result.get("status") == "success"
        ]

        failed = [
            result
            for result in results
            if result.get("status") == "failure"
        ]

        total = len(results)

        if total == 0:
            return {
                "score": 0.0,
                "level": "very_low",
                "reason": "No sources were available."
            }

        if len(successful) == 0:
            return {
                "score": 0.0,
                "level": "very_low",
                "reason": "All sources failed."
            }

        availability_score = len(successful) / total

        normalized_answers = []

        for result in successful:
            answer = result.get("answer")

            if answer:
                normalized_answers.append(
                    self._extract_key_fact(answer)
                )

        agreement_score = self._calculate_agreement(
            normalized_answers
        )

        # Source availability has a stronger influence than
        # agreement because missing sources should reduce confidence.
        score = (
            availability_score * 0.6
            + agreement_score * 0.4
        )

        # A failed source means we should not claim maximum confidence.
        if failed and score > 0.79:
            score = 0.79

        if score >= 0.8:
            level = "high"
        elif score >= 0.6:
            level = "medium"
        elif score >= 0.4:
            level = "low"
        else:
            level = "very_low"

        reason = (
            f"{len(successful)} of {total} sources succeeded; "
            f"{len(failed)} failed. "
            f"Agreement score: {agreement_score:.2f}."
        )

        return {
            "score": round(score, 2),
            "level": level,
            "reason": reason
        }

    # ---------------------------------------------------------
    # AGREEMENT
    # ---------------------------------------------------------

    def _calculate_agreement(
        self,
        answers: List[str]
    ) -> float:

        if len(answers) <= 1:
            return 0.5

        matches = 0
        comparisons = 0

        for i in range(len(answers)):

            for j in range(i + 1, len(answers)):

                comparisons += 1

                if self._facts_match(
                    answers[i],
                    answers[j]
                ):
                    matches += 1

        if comparisons == 0:
            return 0.5

        return matches / comparisons

    # ---------------------------------------------------------
    # KEY FACT EXTRACTION
    # ---------------------------------------------------------

    def _extract_key_fact(
        self,
        answer: str
    ) -> str:

        if not answer:
            return ""

        text = answer.lower().strip()

        # -----------------------------------------------------
        # CEO / PEOPLE
        # -----------------------------------------------------

        known_entities = [
            "satya nadella",
            "tim cook",
            "sundar pichai",
            "andy jassy",
            "elon musk",
            "mark zuckerberg",
            "phil spencer"
        ]

        for entity in known_entities:

            if entity in text:
                return entity

        # -----------------------------------------------------
        # FOUNDING YEARS
        # -----------------------------------------------------

        # Answers such as:
        #
        # "1975"
        # "April 4, 1975."
        # "Microsoft was founded in 1975."
        #
        # should all become:
        #
        # "1975"

        founding_patterns = [
            r"\bfounded\b.*?\b((?:18|19|20)\d{2})\b",
            r"\bfounding\b.*?\b((?:18|19|20)\d{2})\b",
            r"\b((?:18|19|20)\d{2})\b"
        ]

        if (
            "founded" in text
            or "founding" in text
        ):

            for pattern in founding_patterns:

                match = re.search(
                    pattern,
                    text
                )

                if match:
                    return match.group(1)

        # -----------------------------------------------------
        # HEADQUARTERS / LOCATIONS
        # -----------------------------------------------------

        # Normalize common Microsoft headquarters variants:
        #
        # "Redmond, Washington"
        # "Redmond, Washington, United States"
        # "headquartered in Redmond, Washington"
        #
        # into:
        #
        # "redmond, washington"

        location_patterns = [
            r"\bredmond\s*,\s*washington\b",
            r"\bcupertino\s*,\s*california\b",
            r"\bmountain view\s*,\s*california\b",
            r"\bmenlo park\s*,\s*california\b",
            r"\bseattle\s*,\s*washington\b",
            r"\bnew york\s*,\s*new york\b"
        ]

        for pattern in location_patterns:

            match = re.search(
                pattern,
                text
            )

            if match:

                location = match.group(0)

                location = re.sub(
                    r"\s+",
                    " ",
                    location
                )

                return location.strip()

        # -----------------------------------------------------
        # GENERIC YEAR
        # -----------------------------------------------------

        years = re.findall(
            r"\b(?:18|19|20)\d{2}\b",
            text
        )

        if len(years) == 1:
            return years[0]

        # -----------------------------------------------------
        # NORMAL TEXT
        # -----------------------------------------------------

        punctuation = ",.!?;:\"'()[]{}"

        for character in punctuation:
            text = text.replace(
                character,
                " "
            )

        return " ".join(
            text.split()
        )

    # ---------------------------------------------------------
    # FACT COMPARISON
    # ---------------------------------------------------------

    def _facts_match(
        self,
        first: str,
        second: str
    ) -> bool:

        if not first or not second:
            return False

        first = self._normalize_fact(first)
        second = self._normalize_fact(second)

        if first == second:
            return True

        # Handle cases where one fact contains the other.
        if first in second:
            return True

        if second in first:
            return True

        return False

    # ---------------------------------------------------------
    # FACT NORMALIZATION
    # ---------------------------------------------------------

    def _normalize_fact(
        self,
        fact: str
    ) -> str:

        fact = fact.lower().strip()

        # Remove punctuation.
        fact = re.sub(
            r"[.,!?;:\"'()]",
            " ",
            fact
        )

        # Remove common country suffixes from locations.
        fact = re.sub(
            r"\bunited states\b",
            "",
            fact
        )

        fact = re.sub(
            r"\busa\b",
            "",
            fact
        )

        # Collapse whitespace.
        fact = re.sub(
            r"\s+",
            " ",
            fact
        )

        return fact.strip()