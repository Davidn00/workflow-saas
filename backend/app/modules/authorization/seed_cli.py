"""Command-line entry point for authorization initialization."""

import app.db.base  # noqa: F401  (registers every model in Base.metadata)
from app.db.session import SessionLocal
from app.modules.authorization.seed import seed_authorization


def main() -> None:
    """Initialize the built-in authorization catalog."""

    with SessionLocal() as db:
        seed_authorization(db)

    print("Authorization roles and permissions initialized.")


if __name__ == "__main__":
    main()
