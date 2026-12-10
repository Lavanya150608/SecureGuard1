from db import get_db_connection
from init_db import ATTENDANCE_LOCATION_COLUMNS


def migrate_attendance_location():
    connection = get_db_connection()
    cursor = None

    try:
        cursor = connection.cursor()
        cursor.execute("SHOW COLUMNS FROM attendance")
        existing_columns = {row[0] for row in cursor.fetchall()}

        added_columns = []
        for column_name, column_definition in ATTENDANCE_LOCATION_COLUMNS.items():
            if column_name not in existing_columns:
                cursor.execute(
                    f"ALTER TABLE attendance ADD COLUMN {column_name} {column_definition}"
                )
                added_columns.append(column_name)

        connection.commit()
        if added_columns:
            print("Added attendance columns: " + ", ".join(added_columns))
        else:
            print("Attendance location schema is already up to date; no changes made.")
    finally:
        if cursor is not None:
            cursor.close()
        connection.close()


if __name__ == "__main__":
    migrate_attendance_location()
