import sys

class Tee:
    def __init__(self, *streams):
        self.streams = streams

    def write(self, message):
        for stream in self.streams:
            stream.write(message)
            stream.flush()

    def flush(self):
        for stream in self.streams:
            stream.flush()

output_file = open("postgresql_import_output.txt", "w", encoding="utf-8")
sys.stdout = Tee(sys.__stdout__, output_file)
sys.stderr = Tee(sys.__stderr__, output_file)

import pandas as pd
from pathlib import Path
from sqlalchemy import create_engine, URL

# =====================================
# 1. DATABASE CONNECTION
# =====================================

username = "postgres"
password = "postgres"
host = "localhost"
port = 5432
database = "zippto_analysis"

connection_url = URL.create(
    drivername="postgresql+psycopg2",
    username=username,
    password=password,
    host=host,
    port=port,
    database=database
)

engine = create_engine(connection_url)

# =====================================
# 2. OUTPUT FOLDER
# =====================================

project_folder = Path(__file__).resolve().parent.parent
output_folder = project_folder / "output"

# =====================================
# 3. IMPORT CSV FILES
# =====================================

csv_files = list(output_folder.glob("*.csv"))

for file in csv_files:

    table_name = file.stem

    print(f"\nImporting: {file.name}")

    df = pd.read_csv(file, low_memory=False)

    # Replace the existing empty table
    # with a table containing the CSV data.
    df.to_sql(
        name=table_name,
        con=engine,
        if_exists="replace",
        index=False,
        chunksize=1000
    )

    print(f"Table: {table_name}")
    print(f"Rows imported: {len(df)}")

# =====================================
# 4. VERIFY IMPORT
# =====================================

print("\n========== IMPORT SUMMARY ==========")

with engine.connect() as connection:

    for file in csv_files:

        table_name = file.stem

        result = pd.read_sql(
            f'SELECT COUNT(*) AS total_rows FROM "{table_name}"',
            connection
        )

        print(
            f"{table_name}: "
            f"{result.iloc[0]['total_rows']} rows"
        )

engine.dispose()


import pandas as pd
from pathlib import Path
from sqlalchemy import create_engine

# Original raw orders CSV
file_path = Path(__file__).resolve().parent.parent / "data" / "orders.csv"

# Read original data
df = pd.read_csv(file_path)

# Import into PostgreSQL
df.to_sql(
    name="raw_orders",
    con=engine,
    if_exists="replace",
    index=False,
    chunksize=1000
)

print("Raw orders imported:", len(df))

print("\nAll CSV imports completed!")

output_file.close()