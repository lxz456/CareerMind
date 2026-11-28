"""Validate container-only configuration before starting the application."""
import os
import sys
from pathlib import Path


def validate_environment() -> None:
    secret = os.environ.get("JWT_SECRET_KEY", "").strip()
    if len(secret) < 32 or secret.lower().startswith(("replace", "careermind-dev")):
        raise ValueError("JWT_SECRET_KEY must be a new random secret of at least 32 characters")

    api_key = os.environ.get("DASHSCOPE_API_KEY", "").strip()
    if not api_key or api_key.lower().startswith(("your-", "replace")):
        raise ValueError("Set a real DASHSCOPE_API_KEY in the root .env.docker file")


def main() -> None:
    try:
        validate_environment()
        for directory in ("data", "uploads", "chroma_db", "/models/huggingface"):
            Path(directory).mkdir(parents=True, exist_ok=True)
        if len(sys.argv) < 2:
            raise ValueError("No application command was provided")
    except (ValueError, OSError) as exc:
        # Error messages describe configuration; never print credential values.
        print(f"Container startup failed: {exc}", file=sys.stderr)
        sys.exit(1)
    os.execvp(sys.argv[1], sys.argv[1:])


if __name__ == "__main__":
    main()
