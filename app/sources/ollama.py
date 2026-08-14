import requests
from typing import Dict


class OllamaSource:
    def __init__(
        self,
        model: str = "llama3.2:3b",
        base_url: str = "http://localhost:11434",
        timeout: int = 10
    ):
        self.model = model
        self.base_url = base_url
        self.timeout = timeout

    def query(self, question: str) -> Dict:
        url = f"{self.base_url}/api/generate"

        payload = {
            "model": self.model,
            "prompt": (
                "Answer the following factual question briefly and directly. "
                "Give only the answer and one short supporting sentence.\n\n"
                f"Question: {question}"
            ),
            "stream": False
        }

        try:
            response = requests.post(
                url,
                json=payload,
                timeout=self.timeout
            )

            if response.status_code != 200:
                return {
                    "source": "ollama",
                    "status": "failure",
                    "answer": None,
                    "error": f"Ollama returned HTTP {response.status_code}"
                }

            data = response.json()

            if not isinstance(data, dict):
                return {
                    "source": "ollama",
                    "status": "failure",
                    "answer": None,
                    "error": "Malformed Ollama response"
                }

            answer = data.get("response")

            if not answer or not answer.strip():
                return {
                    "source": "ollama",
                    "status": "failure",
                    "answer": None,
                    "error": "Ollama returned an empty response"
                }

            return {
                "source": "ollama",
                "status": "success",
                "answer": answer.strip(),
                "error": None
            }

        except requests.exceptions.Timeout:
            return {
                "source": "ollama",
                "status": "failure",
                "answer": None,
                "error": "Ollama request timed out"
            }

        except requests.exceptions.ConnectionError:
            return {
                "source": "ollama",
                "status": "failure",
                "answer": None,
                "error": "Ollama is unavailable"
            }

        except requests.exceptions.RequestException as error:
            return {
                "source": "ollama",
                "status": "failure",
                "answer": None,
                "error": f"Ollama request failed: {error}"
            }

        except ValueError:
            return {
                "source": "ollama",
                "status": "failure",
                "answer": None,
                "error": "Ollama returned invalid JSON"
            }

        except Exception as error:
            return {
                "source": "ollama",
                "status": "failure",
                "answer": None,
                "error": str(error)
            }