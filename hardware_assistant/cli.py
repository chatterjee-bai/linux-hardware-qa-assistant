
import argparse
import json

from hardware_assistant.agent import (
    answer_question,
    get_hardware_summary,
)


def main():
    parser = argparse.ArgumentParser(
        description="Linux Hardware Q&A Assistant"
    )

    parser.add_argument(
        "question",
        nargs="?",
        help="Ask a question about your Linux laptop."
    )

    parser.add_argument(
        "--summary",
        action="store_true",
        help="Display a structured hardware summary."
    )

    args = parser.parse_args()

    if args.summary:
        summary = get_hardware_summary()
        print(json.dumps(summary, indent=4))
        return

    if args.question:
        print(answer_question(args.question))
        return

    print("Linux Hardware Q&A Assistant")
    print("Type 'exit' to quit.\n")

    while True:
        try:
            question = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if question.lower() in {"exit", "quit"}:
            print("Goodbye!")
            break

        if question:
            print("\nAssistant:", answer_question(question))
            print()


if __name__ == "__main__":
    main()
