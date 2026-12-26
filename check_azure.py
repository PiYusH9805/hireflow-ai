"""Explicit, small live request. Run: python check_azure.py"""

from hireflow.core.azure import check_connection, safe_error

if __name__ == "__main__":
    try:
        print(check_connection())
    except Exception as error:
        print("Connection check failed: " + safe_error(error))
        raise SystemExit(1) from None
