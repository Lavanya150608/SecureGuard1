import re


ACCOUNT_TABLES = {
    "admin": ("admins", "admin_id"),
    "guard": ("guards", "guard_id"),
    "client": ("clients", "client_id"),
}


PASSWORD_RULES = (
    ("at least 8 characters", lambda value: len(value) >= 8),
    ("at least one uppercase letter", lambda value: re.search(r"[A-Z]", value)),
    ("at least one lowercase letter", lambda value: re.search(r"[a-z]", value)),
    ("at least one number", lambda value: re.search(r"[0-9]", value)),
    ("at least one special character", lambda value: re.search(r"[^A-Za-z0-9]", value)),
)


def password_validation_errors(password, confirmation):
    errors = [message for message, check in PASSWORD_RULES if not check(password)]
    if password != confirmation:
        errors.append("Passwords do not match.")
    return errors


def username_validation_error(username):
    username = (username or "").strip()
    if not username:
        return "Username is required."
    if len(username) > 80:
        return "Username must be 80 characters or fewer."
    return None


def username_is_available(cursor, username, excluded_role=None, excluded_id=None):
    """Check all role tables without retrieving account or credential values."""
    for role, (table, id_column) in ACCOUNT_TABLES.items():
        query = f"SELECT 1 FROM {table} WHERE username = %s"
        parameters = [username]
        if role == excluded_role and excluded_id is not None:
            query += f" AND {id_column} <> %s"
            parameters.append(excluded_id)
        cursor.execute(query + " LIMIT 1", tuple(parameters))
        if cursor.fetchone() is not None:
            return False
    return True
