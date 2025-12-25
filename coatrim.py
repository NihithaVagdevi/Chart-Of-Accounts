import pandas as pd
import mariadb
import re
import sys

EXCEL_PATH = r"C:\Users\nihit\Downloads\Master COA - U2 - Parent Account 1.xls"

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "mariadb-pw",   
    "database": "chart_of_accounts",
    "port": 3306
}

def clean_ledger_text(text):
    if not isinstance(text, str):
        return text

    text = re.sub(r'([0-9]+)-', r'\1 ', text)

    text = re.sub(r'\b(u[- ]?2)\b', 'Unit II', text, flags=re.IGNORECASE)

    text = re.sub(r'\b(u[nm]ti|unit)\b', 'Unit', text, flags=re.IGNORECASE)

    text = re.sub(r'\s+', ' ', text).strip()

    return text

try:
    df = pd.read_excel(EXCEL_PATH)
except Exception as e:
    print(f"Failed to read Excel: {e}")
    sys.exit(1)

df = df.iloc[:, :3]
df.columns = ["id", "name_of_ledger", "under_account"]

df = df[pd.to_numeric(df["id"], errors="coerce").notna()]
df["id"] = df["id"].astype(int)

for col in ["name_of_ledger", "under_account"]:
    df[col] = df[col].map(clean_ledger_text)

try:
    conn = mariadb.connect(**DB_CONFIG)
except mariadb.Error as e:
    print(f"MariaDB connection failed: {e}")
    sys.exit(1)

cur = conn.cursor()

insert_sql = """
INSERT INTO coa_trim (id, name_of_ledger, under_account)
VALUES (?, ?, ?)
ON DUPLICATE KEY UPDATE
    name_of_ledger = VALUES(name_of_ledger),
    under_account = VALUES(under_account)
"""

for _, row in df.iterrows():
    cur.execute(
        insert_sql,
        (row["id"], row["name_of_ledger"], row["under_account"])
    )

conn.commit()
cur.close()
conn.close()

print("Data Inserted")
