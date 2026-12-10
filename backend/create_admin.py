
from getpass import getpass

from werkzeug.security import generate_password_hash

from credential_utils import (
    password_validation_errors,
    username_is_available,
    username_validation_error,
)
from db import get_db_connection


def main():
    username = input("Enter admin username: ").strip()
    username_error = username_validation_error(username)
    if username_error:
        print(username_error)
        return

    password = getpass("Create admin password: ")
    confirmation = getpass("Confirm admin password: ")
    errors = password_validation_errors(password, confirmation)
    if errors:
        for error in errors:
            print(error)
        return

    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        if not username_is_available(cursor, username):
            print("That username is already assigned to an account.")
            return

        cursor.execute(
            "INSERT INTO admins (username, password_hash) VALUES (%s, %s)",
            (username, generate_password_hash(password)),
        )
        connection.commit()
        print("Admin account created successfully!")
    except Exception as error:
        if connection is not None:
            try:
                connection.rollback()
            except Exception:
                pass
        print(f"Admin account creation failed ({type(error).__name__}). Check database connectivity and schema.")
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()


if __name__ == "__main__":
    main()
