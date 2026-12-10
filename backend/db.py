
import os
import mysql.connector
from dotenv import load_dotenv

load_dotenv(override=True)

def get_db_connection():
    print("Connecting to TiDB Cloud...")

    connection = mysql.connector.connect(
        host="gateway01.ap-northeast-1.prod.aws.tidbcloud.com",
        port=4000,
        user="3sXEKvduvJUKAko.root",
        password=os.getenv("DB_PASSWORD"),
        database="test",
        ssl_ca="/etc/ssl/cert.pem",
        ssl_verify_cert=True,
        connection_timeout=15,
        use_pure=True
    )

    print("Connection established!")
    return connection
