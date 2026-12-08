
from werkzeug.security import generate_password_hash
from db import get_db_connection

username = input("Enter admin username: ")
password = input("Create admin password: ")

password_hash = generate_password_hash(password)

connection = get_db_connection()
cursor = connection.cursor()

cursor.execute(
    "INSERT INTO admins (username, password_hash) VALUES (%s, %s)",
    (username, password_hash)
)

connection.commit()

cursor.close()
connection.close()

print("Admin account created successfully!")
