import pandas as pd
import mariadb

conn = mariadb.connect(
    host="localhost",
    user="root",
    password="mariadb-pw",
    database="chart_of_accounts",
    port=3306
)

query = "SELECT * FROM coa_new_rows_u3"
df = pd.read_sql(query, conn)

conn.close()
path = r"C:\Users\nihit\Downloads\coa_new_rows_u3.csv"
df.to_csv(path, index=False)

print("Data exported to CSV successfully")
