
print("Starting database connection test...", flush=True)

from db import get_db_connection

print("Database module imported successfully.", flush=True)

try:
    connection = get_db_connection()
    print("SUCCESS! MySQL database connected.", flush=True)
    connection.close()

except Exception as error:
    print("DATABASE CONNECTION FAILED!", flush=True)
    print(repr(error), flush=True)
