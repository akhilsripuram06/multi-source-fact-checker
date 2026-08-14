import re
import requests
from typing import Dict


class WikipediaSource:

    def __init__(self, timeout: int = 5):
        self.timeout = timeout

        self.search_url = (
            "https://en.wikipedia.org/w/api.php"
        )

        self.summary_url = (
            "https://en.wikipedia.org/api/rest_v1/page/summary"
        )

        self.headers = {
            "User-Agent": "MultiSourceFactChecker/1.0"
        }

    # =========================================================
    # MAIN QUERY
    # =========================================================

    def query(self, question: str) -> Dict:

        try:

            search_query = self._build_search_query(
                question
            )

            search_response = requests.get(
                self.search_url,
                params={
                    "action": "query",
                    "list": "search",
                    "srsearch": search_query,
                    "format": "json",
                    "srlimit": 10
                },
                timeout=self.timeout,
                headers=self.headers
            )

            if search_response.status_code != 200:

                return self._failure(
                    f"Wikipedia search returned HTTP "
                    f"{search_response.status_code}"
                )

            search_data = search_response.json()

            if not isinstance(search_data, dict):

                return self._failure(
                    "Malformed Wikipedia search response"
                )

            search_results = (
                search_data
                .get("query", {})
                .get("search", [])
            )

            if not search_results:

                return self._failure(
                    "Wikipedia returned no search results"
                )

            best_result = self._select_best_result(
                question,
                search_results
            )

            if best_result is None:

                return self._failure(
                    "Wikipedia returned no sufficiently "
                    "relevant result"
                )

            page_title = best_result.get("title")

            if not page_title:

                return self._failure(
                    "Wikipedia result had no page title"
                )

            summary_url = (
                self.summary_url
                + "/"
                + page_title.replace(" ", "_")
            )

            summary_response = requests.get(
                summary_url,
                timeout=self.timeout,
                headers=self.headers
            )

            if summary_response.status_code != 200:

                return self._failure(
                    f"Wikipedia summary returned HTTP "
                    f"{summary_response.status_code}"
                )

            summary_data = summary_response.json()

            if not isinstance(summary_data, dict):

                return self._failure(
                    "Malformed Wikipedia summary response"
                )

            extract = summary_data.get("extract")

            if not extract or not extract.strip():

                return self._failure(
                    "Wikipedia returned an empty result"
                )

            return {
                "source": "wikipedia",
                "status": "success",
                "answer": extract.strip(),
                "error": None
            }

        except requests.exceptions.Timeout:

            return self._failure(
                "Wikipedia request timed out"
            )

        except requests.exceptions.ConnectionError:

            return self._failure(
                "Wikipedia is unavailable"
            )

        except requests.exceptions.RequestException as error:

            return self._failure(
                f"Wikipedia request failed: {error}"
            )

        except ValueError:

            return self._failure(
                "Wikipedia returned invalid JSON"
            )

        except Exception as error:

            return self._failure(
                str(error)
            )

    # =========================================================
    # SEARCH QUERY
    # =========================================================

    def _build_search_query(
        self,
        question: str
    ) -> str:

        entity = self._extract_entity(question)

        # Search primarily for the entity.
        #
        # Example:
        # "Who is the CEO of Microsoft?"
        #
        # -> "Microsoft CEO"
        #
        # "When was Microsoft founded?"
        #
        # -> "Microsoft founded"
        #
        # "Where is Microsoft's headquarters?"
        #
        # -> "Microsoft headquarters"

        question_lower = question.lower()

        if entity:

            if "ceo" in question_lower:

                return f"{entity} CEO"

            if (
                "founded" in question_lower
                or "founding" in question_lower
            ):

                return f"{entity} founded"

            if "headquarters" in question_lower:

                return f"{entity} headquarters"

            return entity

        return question

    # =========================================================
    # RESULT SELECTION
    # =========================================================

    def _select_best_result(
        self,
        question: str,
        results
    ):

        question_lower = question.lower()

        entity = self._extract_entity(
            question
        )

        best_result = None
        best_score = -1

        for result in results:

            title = result.get(
                "title",
                ""
            )

            snippet = result.get(
                "snippet",
                ""
            )

            title_lower = title.lower()
            snippet_lower = snippet.lower()

            score = 0

            # -------------------------------------------------
            # ENTITY MATCH
            # -------------------------------------------------

            if entity:

                entity_lower = entity.lower()

                # Exact entity title is useful, but it should
                # NOT automatically win.
                #
                # Attribute evidence is more important.

                if title_lower == entity_lower:

                    score += 10

                elif title_lower.startswith(
                    entity_lower + " "
                ):

                    score += 4

                elif entity_lower in title_lower:

                    score += 2

                if entity_lower in snippet_lower:

                    score += 3

            # -------------------------------------------------
            # CEO QUESTION
            # -------------------------------------------------

            if "ceo" in question_lower:

                if "ceo" in snippet_lower:

                    score += 30

                if "chief executive" in snippet_lower:

                    score += 25

                if (
                    "chief executive officer"
                    in snippet_lower
                ):

                    score += 25

                # A person's page is especially useful if
                # the snippet explicitly connects them to
                # the requested company.

                if (
                    entity
                    and entity.lower() in snippet_lower
                    and (
                        "ceo" in snippet_lower
                        or "chief executive" in snippet_lower
                    )
                ):

                    score += 15

            # -------------------------------------------------
            # FOUNDING QUESTION
            # -------------------------------------------------

            if (
                "founded" in question_lower
                or "founding" in question_lower
            ):

                if "founded" in snippet_lower:

                    score += 30

                if "founding" in snippet_lower:

                    score += 25

                if "established" in snippet_lower:

                    score += 20

                # A founding year is useful evidence.

                if re.search(
                    r"\b(?:18|19|20)\d{2}\b",
                    snippet_lower
                ):

                    score += 10

            # -------------------------------------------------
            # HEADQUARTERS QUESTION
            # -------------------------------------------------

            if "headquarters" in question_lower:

                if "headquarters" in snippet_lower:

                    score += 30

                if "headquartered" in snippet_lower:

                    score += 25

                if "head office" in snippet_lower:

                    score += 20

            # -------------------------------------------------
            # QUESTION WORD MATCHING
            # -------------------------------------------------

            normalized_question = re.sub(
                r"\b([a-z0-9]+)'s\b",
                r"\1",
                question_lower
            )

            question_words = set(
                re.findall(
                    r"\b[a-z0-9]+\b",
                    normalized_question
                )
            )

            for word in question_words:

                if len(word) <= 3:

                    continue

                if word in title_lower:

                    score += 2

                if word in snippet_lower:

                    score += 1

            # -------------------------------------------------
            # PENALISE IRRELEVANT SUBPAGES
            # -------------------------------------------------

            irrelevant_title_patterns = [
                "japan",
                "finland",
                "canada",
                "india",
                "united kingdom",
                "uk",
                "store",
                "studios",
                "gaming",
                "azure",
                "office",
                "windows",
                "teams",
                "research",
                "press",
                "subsidiary"
            ]

            if entity:

                entity_lower = entity.lower()

                if title_lower != entity_lower:

                    for pattern in irrelevant_title_patterns:

                        if pattern in title_lower:

                            score -= 25

            # -------------------------------------------------
            # KEEP BEST RESULT
            # -------------------------------------------------

            if score > best_score:

                best_score = score
                best_result = result

        if best_score <= 0:

            return None

        return best_result

    # =========================================================
    # ENTITY EXTRACTION
    # =========================================================

    def _extract_entity(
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

        return ""

    # =========================================================
    # FAILURE
    # =========================================================

    def _failure(
        self,
        error: str
    ) -> Dict:

        return {
            "source": "wikipedia",
            "status": "failure",
            "answer": None,
            "error": error
        }