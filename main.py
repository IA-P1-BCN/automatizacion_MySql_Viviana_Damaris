import sys

from sqlalchemy.exc import OperationalError, SQLAlchemyError

from src.olist_ETL import export_all


def print_error(message: str) -> None:
    """Print an error message to stderr."""
    print(f"ERROR: {message}", file=sys.stderr)


def db_error_message(exc: SQLAlchemyError) -> str:
    """Return the short driver message (exc.orig) instead of the full SQLAlchemy text."""
    return str(getattr(exc, "orig", None) or exc)


def main() -> int:
    """Run the Olist ETL. Return 0 if everything went well, 1 if something failed."""
    print("Running Olist ETL...")

    try:
        export_all()

    # Configuration: config.py raises it when .env is missing variables
    except RuntimeError as exc:
        print_error(f"{exc}. Check your .env file (see .env.example).")
        return 1

    # A .sql file in queries/ does not exist
    except FileNotFoundError as exc:
        print_error(f"Query file not found: {exc.filename}")
        return 1

    # Empty .sql file, or the grain/revenue validation failed
    except ValueError as exc:
        print_error(f"Data check failed: {exc}")
        print_error("CSV files in output/ may be incomplete or inconsistent. Do not use them.")
        return 1

    # Cannot reach MySQL: server stopped, wrong host/port, wrong user/password.
    # Must go BEFORE SQLAlchemyError, because it is a subclass of it.
    except OperationalError as exc:
        print_error(f"Cannot connect to MySQL: {db_error_message(exc)}")
        print_error("Check that MySQL is running and that DB_HOST, DB_PORT, "
                    "DB_USER and DB_PASSWORD in .env are correct.")
        return 1

    # Any other database error: SQL syntax, missing table or column...
    except SQLAlchemyError as exc:
        print_error(f"SQL error: {db_error_message(exc)}")
        return 1

    print("Done. CSV files saved in output/")
    return 0


if __name__ == "__main__":
    sys.exit(main())