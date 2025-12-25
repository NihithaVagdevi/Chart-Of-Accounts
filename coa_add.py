import pandas as pd
import mariadb

FILE_OLD = r"C:\Users\nihit\Downloads\Master COA - U2 - Parent Account 1.xls"
FILE_NEW = r"C:\Users\nihit\Downloads\COA - U2 - New.xls"

df_old = pd.read_excel(FILE_OLD, header=None)
df_new = pd.read_excel(FILE_NEW, header=None)

cols = ["SLNO", "NAME OF THE LEDGER", "UNDER", "OPENING BALANCE"]
df_old.columns = cols
df_new.columns = cols

for df in (df_old, df_new):
    df["NAME OF THE LEDGER"] = df["NAME OF THE LEDGER"].astype(str).str.strip()
    df["UNDER"] = df["UNDER"].astype(str).str.strip()

df_old = df_old.drop_duplicates()
df_new = df_new.drop_duplicates()

additional_rows = df_new[
    ~df_new["NAME OF THE LEDGER"].isin(df_old["NAME OF THE LEDGER"])
]

print("New rows found:", len(additional_rows))

conn = mariadb.connect(
    host="localhost",
    user="root",
    password="mariadb-pw",
    database="chart_of_accounts",
    port=3306
)

cur = conn.cursor()

insert_sql = """
INSERT INTO coa_new_rows
(slno, name_of_ledger, under_account, opening_balance)
VALUES (?, ?, ?, ?)
"""

for _, row in additional_rows.iterrows():
    cur.execute(insert_sql, (
        int(row["SLNO"]) if pd.notna(row["SLNO"]) else None,
        row["NAME OF THE LEDGER"],
        row["UNDER"],
        float(row["OPENING BALANCE"]) if pd.notna(row["OPENING BALANCE"]) else None
    ))

conn.commit()
cur.close()
conn.close()

print("DONE: New rows inserted into coa_new_rows table")
