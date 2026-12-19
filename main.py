
from core.brain import BigBoyBrain


def main():

    brain = BigBoyBrain()

    print("\n===== BIG BOY =====")
    print("Type 'exit' to quit.\n")

    while True:

        command = input("You: ").strip()

        if command.lower() == "exit":
            break

        if not command:
            continue

        response = brain.process_command(command)

        print("\nBig Boy:", response)


if __name__ == "__main__":
    main()
