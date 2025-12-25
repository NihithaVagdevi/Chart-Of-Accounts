import pandas as pd
import mariadb
import sys
import numpy as np

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "mariadb-pw",
    "database": "chart_of_accounts",
    "port": 3306
}

EXCEL_PATH = r"C:\Users\nihit\Downloads\Master COA - U2 - Parent Account 1.xls"
TABLE_NAME = "account_hierarchy"

def get_connection():
    try:
        return mariadb.connect(**DB_CONFIG)
    except mariadb.Error as e:
        print("DB connection error:", e)
        sys.exit(1)

def create_table(cursor):
    cursor.execute(f"""
        CREATE TABLE IF NOT EXISTS {TABLE_NAME} (
            id INT AUTO_INCREMENT PRIMARY KEY,
            child VARCHAR(200),
            parent VARCHAR(200),
            is_group TINYINT(1)
        )
    """)

def build_hierarchy():
    df = pd.read_excel(EXCEL_PATH, header=None)
    df = df.iloc[:, [1, 2]]
    df.columns = ["child", "parent"]

    # Clean data
    df = df.dropna(subset=["child"])
    df = df[
        ~df["child"].astype(str).str.contains(
            "MGPL|List of Ledgers|Sl\\. No|Date|Period|Name of Ledger|Under",
            case=False,
            na=False
        )
    ]

    df["child"] = df["child"].astype(str).str.strip()
    df["parent"] = df["parent"].astype(str).str.strip()
    df["parent"] = df["parent"].replace("nan", np.nan)

    child_df = pd.DataFrame({
        "child": df["child"],
        "parent": df["parent"],
        "is_group": 0
    })

    parent_map = dict(zip(df["child"], df["parent"]))

    group_rows = []
    for p in df["parent"].dropna().unique():
        if parent_map.get(p) is not None:
            group_rows.append({
                "child": p,
                "parent": parent_map.get(p),
                "is_group": 1
            })

    group_df = pd.DataFrame(group_rows)

    final_df = pd.concat([child_df, group_df], ignore_index=True)
    final_df = final_df.where(pd.notna(final_df), None)

    return final_df

def insert_data(cursor, df):
    cursor.executemany(
        f"INSERT INTO {TABLE_NAME} (child, parent, is_group) VALUES (?, ?, ?)",
        df.values.tolist()
    )

def main():
    conn = None
    cursor = None

    try:
        final_df = build_hierarchy()

        conn = get_connection()
        cursor = conn.cursor()

        create_table(cursor)
        insert_data(cursor, final_df)
        conn.commit()

        print("Correct data inserted")
        print(final_df.head(20))

    except Exception as e:
        print("Error:", repr(e))
        if conn:
            conn.rollback()

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

if __name__ == "__main__":
    main()
