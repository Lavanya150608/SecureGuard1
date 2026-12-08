
from getpass import getpass
from werkzeug.security import generate_password_hash
from db import get_db_connection

print("SECUREGUARD - ACCOUNT SETUP")
print("1. Guard")
print("2. Client")

choice = input("Choose account type (1 or 2): ")

if choice == "1":
    table = "guards"
    id_column = "guard_id"
elif choice == "2":
    table = "clients"
    id_column = "client_id"
else:
    print("Invalid choice!")
    exit()

account_id = input("Enter account ID: ").strip()
username = input("Enter username: ").strip()
password = getpass("Create password: ")

if not account_id.isdigit() or not username or not password:
    print("Invalid input. Please try again.")
    exit()

password_hash = generate_password_hash(password)

connection = get_db_connection()
cursor = connection.cursor()

query = f"""
    UPDATE {table}
    SET username = %s, password_hash = %s
    WHERE {id_column} = %s
"""

cursor.execute(query, (username, password_hash, account_id))
connection.commit()

if cursor.rowcount > 0:
    print("Login credentials saved successfully!")
else:
    print("No account found with that ID.")

cursor.close()
connection.close()
