from getpass import getpass

from werkzeug.security import generate_password_hash

from credential_utils import (
    ACCOUNT_TABLES,
    password_validation_errors,
    username_is_available,
    username_validation_error,
)
from db import get_db_connection


ROLE_LABELS = {
    "admin": "Admin",
    "guard": "Guard",
    "client": "Client",
}


def list_accounts(cursor):
    """Display existing account identifiers and usernames, never password data."""
    accounts_by_role = {}
    for role, (table, id_column) in ACCOUNT_TABLES.items():
        cursor.execute(
            f"SELECT {id_column}, username FROM {table} ORDER BY {id_column}"
        )
        accounts_by_role[role] = cursor.fetchall()

    print("\nExisting SecureGuard accounts")
    for role in ACCOUNT_TABLES:
        print(f"\n{ROLE_LABELS[role]} accounts:")
        accounts = accounts_by_role[role]
        if not accounts:
            print("  No accounts found.")
            continue
        _, id_column = ACCOUNT_TABLES[role]
        for account in accounts:
            username = account["username"] or "(not set)"
            print(f"  ID {account[id_column]}: {username}")
    return accounts_by_role


def update_account(cursor, connection, role, account_id, username, password):
    table, id_column = ACCOUNT_TABLES[role]
    cursor.execute(
        f"UPDATE {table} SET username = %s, password_hash = %s "
        f"WHERE {id_column} = %s",
        (username, generate_password_hash(password), account_id),
    )
    if cursor.rowcount != 1:
        connection.rollback()
        print("No account was updated. Refresh the account list and try again.")
        return False

    connection.commit()
    print(f"{ROLE_LABELS[role]} account ID {account_id} credentials updated successfully.")
    return True


def reset_one_account(cursor, connection):
    role_value = input("Account type (admin/guard/client), or Q to finish: ").strip().lower()
    if role_value in ("q", "quit"):
        return False
    if role_value not in ACCOUNT_TABLES:
        print("Choose admin, guard, or client.")
        return True

    account_id_value = input(f"Existing {ROLE_LABELS[role_value]} account ID: ").strip()
    if not account_id_value.isdigit() or int(account_id_value) < 1:
        print("Enter a valid positive account ID.")
        return True
    account_id = int(account_id_value)

    table, id_column = ACCOUNT_TABLES[role_value]
    cursor.execute(
        f"SELECT {id_column}, username FROM {table} WHERE {id_column} = %s",
        (account_id,),
    )
    account = cursor.fetchone()
    if account is None:
        print("No existing account was found for that type and ID.")
        return True

    username = input("New username: ").strip()
    username_error = username_validation_error(username)
    if username_error:
        print(username_error)
        return True

    password = getpass("New password: ")
    confirmation = getpass("Confirm new password: ")
    errors = password_validation_errors(password, confirmation)
    if errors:
        for error in errors:
            print(error)
        return True

    if not username_is_available(
        cursor,
        username,
        excluded_role=role_value,
        excluded_id=account_id,
    ):
        print("That username is already assigned to an account.")
        return True

    print(f"Selected target: {ROLE_LABELS[role_value]} account ID {account_id}.")
    if input("Apply this credential update? (y/N): ").strip().lower() != "y":
        print("Update cancelled; no account was changed.")
        return True

    update_account(cursor, connection, role_value, account_id, username, password)
    return True


def main():
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        list_accounts(cursor)

        while True:
            try:
                should_continue = reset_one_account(cursor, connection)
            except (EOFError, KeyboardInterrupt):
                print("\nCredential reset utility stopped.")
                break
            except Exception as error:
                try:
                    connection.rollback()
                except Exception:
                    pass
                print(
                    "Credential operation failed "
                    f"({type(error).__name__}). No success was reported."
                )
                break

            if not should_continue:
                break
    except Exception as error:
        print(
            "Could not connect to or read the TiDB account tables "
            f"({type(error).__name__}). Check database connectivity and schema."
        )
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()


if __name__ == "__main__":
    main()
