
from getpass import getpass

from werkzeug.security import generate_password_hash

from credential_utils import (
    ACCOUNT_TABLES,
    password_validation_errors,
    username_is_available,
    username_validation_error,
)
from db import get_db_connection


ROLE_CHOICES = {"1": "admin", "2": "guard", "3": "client"}


def main():
    print("SECUREGUARD - RESET EXISTING ACCOUNT CREDENTIALS")
    print("1. Admin")
    print("2. Guard")
    print("3. Client")

    role = ROLE_CHOICES.get(input("Choose account type (1-3): ").strip())
    if role is None:
        print("Invalid account type.")
        return

    account_id_value = input("Enter existing account ID: ").strip()
    if not account_id_value.isdigit() or int(account_id_value) < 1:
        print("Enter a valid positive account ID.")
        return

    username = input("Enter new username: ").strip()
    username_error = username_validation_error(username)
    if username_error:
        print(username_error)
        return

    password = getpass("Create new password: ")
    confirmation = getpass("Confirm new password: ")
    errors = password_validation_errors(password, confirmation)
    if errors:
        for error in errors:
            print(error)
        return

    table, id_column = ACCOUNT_TABLES[role]
    account_id = int(account_id_value)
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            f"SELECT {id_column} FROM {table} WHERE {id_column} = %s",
            (account_id,),
        )
        if cursor.fetchone() is None:
            print("No existing account was found for that ID and account type.")
            return

        if not username_is_available(
            cursor, username, excluded_role=role, excluded_id=account_id
        ):
            print("That username is already assigned to an account.")
            return

        cursor.execute(
            f"UPDATE {table} SET username = %s, password_hash = %s "
            f"WHERE {id_column} = %s",
            (username, generate_password_hash(password), account_id),
        )
        connection.commit()
        print(f"{role.title()} credentials updated successfully.")
    except Exception as error:
        if connection is not None:
            try:
                connection.rollback()
            except Exception:
                pass
        print(f"Credential reset failed ({type(error).__name__}). Check database connectivity and schema.")
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()


if __name__ == "__main__":
    main()
