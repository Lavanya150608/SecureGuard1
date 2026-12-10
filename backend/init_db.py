from db import get_db_connection


TABLES = (
    """
    CREATE TABLE IF NOT EXISTS admins (
        admin_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
        username VARCHAR(80) NOT NULL,
        password_hash VARCHAR(255) NOT NULL,
        PRIMARY KEY (admin_id),
        UNIQUE KEY uq_admins_username (username)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """,
    """
    CREATE TABLE IF NOT EXISTS guards (
        guard_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
        name VARCHAR(150) NOT NULL,
        phone VARCHAR(20) NOT NULL,
        email VARCHAR(254) NULL,
        address TEXT NULL,
        gender VARCHAR(30) NULL,
        joining_date DATE NULL,
        salary DECIMAL(12, 2) NULL,
        status VARCHAR(30) NOT NULL DEFAULT 'Active',
        username VARCHAR(80) NULL,
        password_hash VARCHAR(255) NULL,
        PRIMARY KEY (guard_id),
        UNIQUE KEY uq_guards_username (username),
        KEY ix_guards_name (name)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """,
    """
    CREATE TABLE IF NOT EXISTS clients (
        client_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
        company_name VARCHAR(180) NOT NULL,
        contact_person VARCHAR(150) NULL,
        phone VARCHAR(20) NOT NULL,
        email VARCHAR(254) NULL,
        address TEXT NULL,
        username VARCHAR(80) NULL,
        password_hash VARCHAR(255) NULL,
        PRIMARY KEY (client_id),
        UNIQUE KEY uq_clients_username (username),
        KEY ix_clients_company_name (company_name)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """,
    """
    CREATE TABLE IF NOT EXISTS sites (
        site_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
        site_name VARCHAR(180) NOT NULL,
        location TEXT NOT NULL,
        client_id BIGINT UNSIGNED NOT NULL,
        PRIMARY KEY (site_id),
        KEY ix_sites_client_id (client_id),
        KEY ix_sites_site_name (site_name),
        CONSTRAINT fk_sites_client
            FOREIGN KEY (client_id) REFERENCES clients (client_id)
            ON UPDATE CASCADE ON DELETE CASCADE
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """,
    """
    CREATE TABLE IF NOT EXISTS shifts (
        shift_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
        guard_id BIGINT UNSIGNED NOT NULL,
        site_id BIGINT UNSIGNED NOT NULL,
        shift_date DATE NOT NULL,
        start_time TIME NOT NULL,
        end_time TIME NOT NULL,
        PRIMARY KEY (shift_id),
        KEY ix_shifts_guard_date (guard_id, shift_date),
        KEY ix_shifts_site_date (site_id, shift_date),
        CONSTRAINT fk_shifts_guard
            FOREIGN KEY (guard_id) REFERENCES guards (guard_id)
            ON UPDATE CASCADE ON DELETE CASCADE,
        CONSTRAINT fk_shifts_site
            FOREIGN KEY (site_id) REFERENCES sites (site_id)
            ON UPDATE CASCADE ON DELETE CASCADE
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """,
    """
    CREATE TABLE IF NOT EXISTS attendance (
        attendance_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
        guard_id BIGINT UNSIGNED NOT NULL,
        site_id BIGINT UNSIGNED NOT NULL,
        attendance_date DATE NOT NULL,
        check_in TIME NULL,
        check_out TIME NULL,
        status VARCHAR(30) NOT NULL DEFAULT 'Present',
        check_in_latitude DECIMAL(10, 7) NULL,
        check_in_longitude DECIMAL(10, 7) NULL,
        check_out_latitude DECIMAL(10, 7) NULL,
        check_out_longitude DECIMAL(10, 7) NULL,
        PRIMARY KEY (attendance_id),
        UNIQUE KEY uq_attendance_guard_site_date (guard_id, site_id, attendance_date),
        KEY ix_attendance_site_date (site_id, attendance_date),
        CONSTRAINT fk_attendance_guard
            FOREIGN KEY (guard_id) REFERENCES guards (guard_id)
            ON UPDATE CASCADE ON DELETE CASCADE,
        CONSTRAINT fk_attendance_site
            FOREIGN KEY (site_id) REFERENCES sites (site_id)
            ON UPDATE CASCADE ON DELETE CASCADE
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """,
    """
    CREATE TABLE IF NOT EXISTS incidents (
        incident_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
        guard_id BIGINT UNSIGNED NULL,
        site_id BIGINT UNSIGNED NULL,
        incident_date DATE NOT NULL,
        description TEXT NOT NULL,
        severity VARCHAR(20) NOT NULL,
        status VARCHAR(30) NOT NULL DEFAULT 'Reported',
        PRIMARY KEY (incident_id),
        KEY ix_incidents_guard_date (guard_id, incident_date),
        KEY ix_incidents_site_date (site_id, incident_date),
        KEY ix_incidents_severity (severity),
        CONSTRAINT fk_incidents_guard
            FOREIGN KEY (guard_id) REFERENCES guards (guard_id)
            ON UPDATE CASCADE ON DELETE SET NULL,
        CONSTRAINT fk_incidents_site
            FOREIGN KEY (site_id) REFERENCES sites (site_id)
            ON UPDATE CASCADE ON DELETE SET NULL
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """,
)

ATTENDANCE_LOCATION_COLUMNS = {
    "check_in_latitude": "DECIMAL(10, 7) NULL",
    "check_in_longitude": "DECIMAL(10, 7) NULL",
    "check_in_location_method": "VARCHAR(16) NULL",
    "check_out_latitude": "DECIMAL(10, 7) NULL",
    "check_out_longitude": "DECIMAL(10, 7) NULL",
    "check_out_location_method": "VARCHAR(16) NULL",
}


def ensure_attendance_location_columns(cursor):
    """Add only missing attendance location columns; preserve every existing row."""
    cursor.execute("SHOW COLUMNS FROM attendance")
    existing_columns = {row[0] for row in cursor.fetchall()}

    for column_name, column_definition in ATTENDANCE_LOCATION_COLUMNS.items():
        if column_name not in existing_columns:
            cursor.execute(
                f"ALTER TABLE attendance ADD COLUMN {column_name} {column_definition}"
            )


def initialize_database():
    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        for statement in TABLES:
            cursor.execute(statement)

        ensure_attendance_location_columns(cursor)
        connection.commit()

        print("SecureGuard database initialization completed successfully.")
        print("Verified/created tables: admins, guards, clients, sites, shifts, attendance, incidents.")
    except Exception as error:
        if connection is not None:
            try:
                connection.rollback()
            except Exception:
                pass
        print("SecureGuard database initialization failed.")
        print(f"Error: {error}")
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()


if __name__ == "__main__":
    initialize_database()
