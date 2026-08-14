import csv
from pathlib import Path
from typing import Optional, Dict


class CSVSource:
    def __init__(self, file_path: str):
        self.file_path = Path(file_path)

    def query(self, entity: str, attribute: str) -> Dict:
        try:
            if not self.file_path.exists():
                return {
                    "source": "reference_csv",
                    "status": "failure",
                    "answer": None,
                    "error": "CSV file not found"
                }

            with open(self.file_path, "r", encoding="utf-8") as file:
                reader = csv.DictReader(file)

                for row in reader:
                    if (
                        row.get("entity", "").strip().lower() == entity.strip().lower()
                        and
                        row.get("attribute", "").strip().lower() == attribute.strip().lower()
                    ):
                        return {
                            "source": "reference_csv",
                            "status": "success",
                            "answer": row.get("value"),
                            "error": None
                        }

            return {
                "source": "reference_csv",
                "status": "failure",
                "answer": None,
                "error": "No matching fact found"
            }

        except Exception as error:
            return {
                "source": "reference_csv",
                "status": "failure",
                "answer": None,
                "error": str(error)
            }