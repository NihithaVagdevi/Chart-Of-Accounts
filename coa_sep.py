import pandas as pd
import mariadb
import sys
import os

CSV_FILE = r"C:\Users\nihit\Downloads\coa_new_rows.csv"  
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "mariadb-pw",  
    "database": "chart_of_accounts",
    "port": 3306
}

if not os.path.exists(CSV_FILE):
    print(f"Error: File not found: {CSV_FILE}")
    sys.exit(1)

df = pd.read_csv(CSV_FILE)

df.columns = df.columns.str.strip().str.lower()
print("Columns after normalization:", df.columns.tolist())

if 'under_account' not in df.columns:
    print("Error: 'under_account' column not found in CSV.")
    sys.exit(1)

columns_to_keep = ['name_of_ledger', 'under_account', 'opening_balance']
df = df[columns_to_keep]

df['under_account'] = df['under_account'].astype(str).str.strip()
df['default_account'] = df['under_account']

creditors = df[df['under_account'].str.lower().str.startswith("sundry creditors")]
debtors = df[df['under_account'].str.lower().str.startswith("sundry debtors")]
main_table_df = df[~df['under_account'].str.lower().str.startswith(("sundry creditors", "sundry debtors"))]

try:
    conn = mariadb.connect(**DB_CONFIG)
    cur = conn.cursor()
except mariadb.Error as e:
    print(f"Error connecting to MariaDB: {e}")
    sys.exit(1)

def create_table(table_name):
    sql = f"""
    CREATE TABLE IF NOT EXISTS `{table_name}` (
        id INT AUTO_INCREMENT PRIMARY KEY,
        name_of_ledger VARCHAR(255),
        under_account VARCHAR(255),
        opening_balance DECIMAL(15,2),
        default_account VARCHAR(255),
        UNIQUE KEY unique_row (name_of_ledger, under_account)
    );
    """
    cur.execute(sql)
    conn.commit()
    print(f"Table {table_name} created successfully!")

create_table("chart_of_accounts_main")
create_table("sundry_creditors")
create_table("sundry_debtors")

def insert_data(table_name, dataframe):
    if dataframe.empty:
        print(f"No data to insert into {table_name}")
        return

    dataframe = dataframe.astype(object).where(pd.notnull(dataframe), None)
    cols = ", ".join([f"`{c}`" for c in dataframe.columns])
    placeholders = ", ".join(["%s"] * len(dataframe.columns))
    sql = f"INSERT IGNORE INTO `{table_name}` ({cols}) VALUES ({placeholders})"

    for row in dataframe.itertuples(index=False, name=None):
        cur.execute(sql, row)
    conn.commit()
    print(f"{len(dataframe)} rows inserted into {table_name} successfully!")

insert_data("chart_of_accounts_main", main_table_df)
insert_data("sundry_creditors", creditors)
insert_data("sundry_debtors", debtors)

cur.close()
conn.close()
print("All done!")
