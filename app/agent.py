from typing import List, Dict
import re

from app.planner import SourcePlanner
from app.sources.csv_source import CSVSource
from app.sources.ollama import OllamaSource
from app.sources.wikipedia import WikipediaSource
from app.confidence import ConfidenceCalculator
from app.models import FactCheckResult, SourceResult
from app.evidence import EvidenceValidator


class FactCheckingAgent:

    def __init__(self):
        self.planner = SourcePlanner()

        self.wikipedia = WikipediaSource()
        self.ollama = OllamaSource()
        self.csv = CSVSource("data/reference_data.csv")

        self.confidence_calculator = ConfidenceCalculator()
        self.evidence_validator = EvidenceValidator()

    # =========================================================
    # MAIN AGENT
    # =========================================================

    def run(self, question: str) -> FactCheckResult:

        planned_sources = self.planner.plan(question)

        print(f"\nQuestion: {question}")
        print(f"Planned sources: {planned_sources}\n")

        results = []
        raw_answers = []

        for index, source_name in enumerate(planned_sources):

            print(f"Querying {source_name}...")

            try:
                result = self._query_source(
                    source_name,
                    question
                )

                # Keep the original source response before
                # evidence validation.
                raw_answers.append({
                    "source": source_name,
                    "status": result.get("status"),
                    "answer": result.get("answer"),
                    "error": result.get("error")
                })

                # Validate the source against the actual question.
                result = self.evidence_validator.validate(
                    question,
                    result
                )

            except Exception as error:

                result = {
                    "source": source_name,
                    "status": "failure",
                    "answer": None,
                    "error": f"Unexpected source error: {error}"
                }

                raw_answers.append({
                    "source": source_name,
                    "status": "failure",
                    "answer": None,
                    "error": str(error)
                })

            results.append(result)

            if result["status"] == "success":

                print(
                    f"✓ {source_name} succeeded"
                )

            else:

                print(
                    f"✗ {source_name} failed: "
                    f"{result['error']}"
                )

            if index < len(planned_sources) - 1:

                next_source = planned_sources[index + 1]

                if result["status"] == "failure":

                    print(
                        f"Agent decision: {source_name} failed; "
                        f"continuing with {next_source}"
                    )

                else:

                    print(
                        f"Agent decision: next source will be "
                        f"{next_source}"
                    )

        confidence = self.confidence_calculator.calculate(
            results
        )

        answer = self._select_answer(
            question,
            results
        )

        explanation = self._build_explanation(
            question,
            results,
            confidence,
            raw_answers
        )

        source_models = [
            SourceResult(**result)
            for result in results
        ]

        return FactCheckResult(
            question=question,
            answer=answer,
            confidence=confidence["score"],
            explanation=explanation,
            sources=source_models
        )

    # =========================================================
    # SOURCE QUERYING
    # =========================================================

    def _query_source(
        self,
        source_name: str,
        question: str
    ) -> Dict:

        if source_name == "wikipedia":

            topic = self._extract_topic(question)

            return self.wikipedia.query(topic)

        if source_name == "ollama":

            return self.ollama.query(question)

        if source_name == "reference_csv":

            entity, attribute = self._extract_csv_query(
                question
            )

            if not entity or not attribute:

                return {
                    "source": "reference_csv",
                    "status": "failure",
                    "answer": None,
                    "error": (
                        "Could not determine CSV entity "
                        "or attribute"
                    )
                }

            return self.csv.query(
                entity,
                attribute
            )

        return {
            "source": source_name,
            "status": "failure",
            "answer": None,
            "error": "Unknown source"
        }

    # =========================================================
    # ANSWER SELECTION
    # =========================================================

    def _select_answer(
        self,
        question: str,
        results: List[Dict]
    ) -> str:

        successful = [
            result
            for result in results
            if result.get("status") == "success"
            and result.get("answer")
        ]

        if not successful:

            return (
                "Unable to determine an answer from "
                "the available sources."
            )

        fact_groups = {}

        for result in successful:

            fact = self._extract_fact(
                result["answer"],
                question
            )

            if fact:

                fact_groups.setdefault(
                    fact,
                    []
                ).append(result)

        # -----------------------------------------------------
        # Compare extracted facts
        # -----------------------------------------------------

        if fact_groups:

            sorted_groups = sorted(
                fact_groups.items(),
                key=lambda item: len(item[1]),
                reverse=True
            )

            largest_fact = sorted_groups[0][0]
            majority_results = sorted_groups[0][1]

            largest_size = len(majority_results)

            second_size = (
                len(sorted_groups[1][1])
                if len(sorted_groups) > 1
                else 0
            )

            # Genuine tie between different facts.
            if (
                len(sorted_groups) > 1
                and largest_size == second_size
            ):

                return (
                    "The available sources disagree, "
                    "so the answer is uncertain."
                )

            # Prefer reference CSV when it supports
            # the majority answer.
            for result in majority_results:

                if result["source"] == "reference_csv":

                    return result["answer"]

            return majority_results[0]["answer"]

        # -----------------------------------------------------
        # No extractable fact
        # -----------------------------------------------------

        for result in successful:

            if result["source"] == "reference_csv":

                return result["answer"]

        return successful[0]["answer"]

    # =========================================================
    # EXPLANATION
    # =========================================================

    def _build_explanation(
        self,
        question: str,
        results: List[Dict],
        confidence: Dict,
        raw_answers: List[Dict]
    ) -> str:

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

        parts = [
            confidence["reason"]
        ]

        # -----------------------------------------------------
        # SUCCESSFUL SOURCES
        # -----------------------------------------------------

        if successful:

            successful_names = ", ".join(
                result["source"]
                for result in successful
            )

            parts.append(
                f"Successful sources: {successful_names}."
            )

        # -----------------------------------------------------
        # FAILED SOURCES
        # -----------------------------------------------------

        if failed:

            failure_details = "; ".join(
                f"{result['source']}: {result['error']}"
                for result in failed
            )

            parts.append(
                f"Failed sources: {failure_details}."
            )

        # -----------------------------------------------------
        # VALIDATED SUCCESSFUL FACTS
        # -----------------------------------------------------

        successful_facts = {}

        for result in successful:

            answer = result.get("answer")

            if not answer:
                continue

            fact = self._extract_fact(
                answer,
                question
            )

            if fact:

                successful_facts.setdefault(
                    fact,
                    []
                ).append(
                    result["source"]
                )

        # -----------------------------------------------------
        # VALIDATED SOURCE CONFLICT
        # -----------------------------------------------------

        if len(successful_facts) > 1:

            conflict_details = []

            for fact, sources in successful_facts.items():

                source_names = ", ".join(sources)

                conflict_details.append(
                    f"{source_names} reported '{fact}'"
                )

            parts.append(
                "Sources disagreed: "
                + "; ".join(conflict_details)
                + "."
            )

            parts.append(
                "The final answer was selected from the "
                "majority-supported evidence, so confidence "
                "was reduced."
            )

        # -----------------------------------------------------
        # RAW SOURCE RESPONSES
        # -----------------------------------------------------

        raw_facts = {}

        for item in raw_answers:

            answer = item.get("answer")

            if not answer:
                continue

            fact = self._extract_fact(
                answer,
                question
            )

            if fact:

                raw_facts.setdefault(
                    fact,
                    []
                ).append(
                    item["source"]
                )

        # -----------------------------------------------------
        # RAW CONFLICT
        # -----------------------------------------------------

        if len(raw_facts) > 1:

            # Only report raw conflict if there was not
            # already a validated conflict.
            if len(successful_facts) <= 1:

                conflict_details = []

                for fact, sources in raw_facts.items():

                    source_names = ", ".join(sources)

                    conflict_details.append(
                        f"{source_names} reported '{fact}'"
                    )

                parts.append(
                    "Source responses contained a conflict: "
                    + "; ".join(conflict_details)
                    + "."
                )

                parts.append(
                    "The conflicting evidence from failed "
                    "sources was rejected during validation "
                    "and was not used to determine the final answer."
                )

        # -----------------------------------------------------
        # CONSISTENT SUCCESSFUL SOURCES
        # -----------------------------------------------------

        elif len(successful) > 1:

            parts.append(
                "The successful sources provided "
                "consistent evidence."
            )

        # -----------------------------------------------------
        # FAILED SOURCE IMPACT
        # -----------------------------------------------------

        if failed and successful:

            parts.append(
                "Confidence was reduced because one or more "
                "planned sources failed."
            )

        return " ".join(parts)

    # =========================================================
    # FACT EXTRACTION
    # =========================================================

    def _extract_fact(
        self,
        answer: str,
        question: str = None
    ) -> str:

        if not answer:
            return ""

        text = answer.lower().strip()

        question_lower = (
            question.lower()
            if question
            else ""
        )

        # =====================================================
        # 1. CAPITAL QUESTIONS
        # =====================================================

        if "capital" in question_lower:

            negative_capital_patterns = [
                "there is no capital",
                "there is not a capital",
                "has no capital",
                "does not have a capital",
                "no capital"
            ]

            for pattern in negative_capital_patterns:

                if pattern in text:

                    return "no capital"

            # Look for direct capital answers.
            capital_match = re.search(
                r"(?:capital of [a-z ]+ is|capital is)\s+"
                r"([A-Z][A-Za-z ]+)",
                answer
            )

            if capital_match:

                return (
                    capital_match.group(1)
                    .strip()
                    .lower()
                )

            return ""

        # =====================================================
        # 2. FOUNDING QUESTIONS
        # =====================================================

        if (
            "founded" in question_lower
            or "founding" in question_lower
            or "when was" in question_lower
            and "founded" in question_lower
        ):

            years = re.findall(
                r"\b(?:18|19|20)\d{2}\b",
                text
            )

            if years:

                # Prefer the year appearing close to
                # "founded" or "established".
                for year in years:

                    position = text.find(year)

                    surrounding_text = text[
                        max(0, position - 80):
                        position + 80
                    ]

                    if (
                        "founded" in surrounding_text
                        or "founding" in surrounding_text
                        or "established" in surrounding_text
                    ):

                        return year

                # If there is only one year, use it.
                if len(years) == 1:

                    return years[0]

                return years[0]

            return ""

        # =====================================================
        # 3. CEO QUESTIONS
        # =====================================================

        if (
            "ceo" in question_lower
            or "chief executive" in question_lower
        ):

            known_ceos = [
                "satya nadella",
                "tim cook",
                "sundar pichai",
                "andy jassy",
                "elon musk",
                "mark zuckerberg",
                "phil spencer"
            ]

            for person in known_ceos:

                if person in text:

                    return person

            # Try to extract:
            #
            # "The CEO is John Smith"
            # "CEO: John Smith"
            # "John Smith is the CEO"

            patterns = [
                r"ceo\s*(?:is|:)\s*"
                r"([a-z]+(?:\s+[a-z]+){1,3})",

                r"([a-z]+(?:\s+[a-z]+){1,3})"
                r"\s+is\s+(?:the\s+)?ceo"
            ]

            for pattern in patterns:

                match = re.search(
                    pattern,
                    text
                )

                if match:

                    return (
                        match.group(1)
                        .strip()
                        .lower()
                    )

            return ""

        # =====================================================
        # 4. HEADQUARTERS QUESTIONS
        # =====================================================

        if "headquarters" in question_lower:

            known_locations = [
                "redmond, washington",
                "redmond",
                "cupertino, california",
                "cupertino",
                "mountain view, california",
                "mountain view",
                "menlo park, california",
                "menlo park",
                "seattle, washington",
                "seattle",
                "new york"
            ]

            for location in known_locations:

                if location in text:

                    return location

            patterns = [
                r"headquartered in\s+"
                r"([a-z]+(?:,\s*[a-z]+){0,2})",

                r"headquarters(?: are| is)?\s*(?:in|at)?\s*"
                r"([a-z]+(?:,\s*[a-z]+){0,2})"
            ]

            for pattern in patterns:

                match = re.search(
                    pattern,
                    text
                )

                if match:

                    return (
                        match.group(1)
                        .strip()
                        .lower()
                    )

            return ""

        # =====================================================
        # 5. GENERIC NEGATIVE FACTS
        # =====================================================

        negative_patterns = [
            "there is no ",
            "there are no ",
            "does not have ",
            "do not have ",
            "has no ",
            "have no "
        ]

        for pattern in negative_patterns:

            if pattern in text:

                normalized = re.sub(
                    r"\s+",
                    " ",
                    text
                )

                return normalized

        # =====================================================
        # 6. GENERIC YEAR EXTRACTION
        # =====================================================

        years = re.findall(
            r"\b(?:18|19|20)\d{2}\b",
            text
        )

        if len(years) == 1:

            return years[0]

        # =====================================================
        # 7. GENERIC NORMALIZATION
        # =====================================================

        punctuation = ",.!?;:\"'()[]{}"

        for character in punctuation:

            text = text.replace(
                character,
                " "
            )

        return " ".join(
            text.split()
        )

    # =========================================================
    # TOPIC EXTRACTION
    # =========================================================

    def _extract_topic(
        self,
        question: str
    ) -> str:

        question_lower = question.lower()

        known_entities = [
            "Microsoft",
            "Apple",
            "Google",
            "Amazon",
            "Tesla",
            "Meta"
        ]

        for entity in known_entities:

            if entity.lower() in question_lower:

                return entity

        return question.strip(" ?")

    # =========================================================
    # CSV QUERY EXTRACTION
    # =========================================================

    def _extract_csv_query(
        self,
        question: str
    ):

        question_lower = question.lower()

        entities = {
            "microsoft": "Microsoft",
            "apple": "Apple",
            "google": "Google",
            "amazon": "Amazon",
            "tesla": "Tesla",
            "meta": "Meta"
        }

        entity = None

        for key, value in entities.items():

            if key in question_lower:

                entity = value
                break

        if entity is None:

            return "", ""

        if "ceo" in question_lower:

            attribute = "ceo"

        elif (
            "founded" in question_lower
            or "founding" in question_lower
        ):

            attribute = "founded"

        elif "headquarters" in question_lower:

            attribute = "headquarters"

        else:

            attribute = ""

        return entity, attribute