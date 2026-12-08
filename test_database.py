
from src.database import create_connection, initialize_database

initialize_database()

connection = create_connection()
cursor = connection.cursor()

cursor.execute("""
    SELECT name
    FROM sqlite_master
    WHERE type = 'table'
""")

tables = cursor.fetchall()

print("\nTables created:")
for table in tables:
    print(table[0])

connection.close()
