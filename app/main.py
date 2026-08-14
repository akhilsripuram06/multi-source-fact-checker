import argparse
import json

from app.agent import FactCheckingAgent


def main():
    parser = argparse.ArgumentParser(
        description="Multi-source factual question checker"
    )

    parser.add_argument(
        "question",
        help="Factual question to verify"
    )

    parser.add_argument(
        "--disable-source",
        choices=[
            "wikipedia",
            "ollama",
            "reference_csv"
        ],
        help="Disable one source for this run"
    )

    args = parser.parse_args()

    agent = FactCheckingAgent()

    # Allow a source to be deliberately disabled.
    # This is useful for testing graceful degradation
    # and for the assessment demo.
    if args.disable_source:
        print(
            f"\nSource disabled for this run: "
            f"{args.disable_source}\n"
        )

        if args.disable_source == "wikipedia":
            agent.wikipedia = None

        elif args.disable_source == "ollama":
            agent.ollama = None

        elif args.disable_source == "reference_csv":
            agent.csv = None

    result = agent.run(args.question)

    print("\nFINAL ANSWER")
    print("=" * 60)

    print(
        json.dumps(
            result.model_dump(),
            indent=2
        )
    )


if __name__ == "__main__":
    main()