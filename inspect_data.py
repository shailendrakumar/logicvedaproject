
import duckdb
import polars as pl

FILE_PATH = "data/raw/tripdata.parquet"

con = duckdb.connect()

print("\n========== DUCKDB SCHEMA ==========")

schema = con.execute(
    f"DESCRIBE SELECT * FROM read_parquet('{FILE_PATH}')"
).fetchdf()

print(schema.to_string(index=False))

print("\n========== ROW COUNT ==========")

count = con.execute(
    f"SELECT COUNT(*) FROM read_parquet('{FILE_PATH}')"
).fetchone()[0]

print(f"Total records: {count:,}")

print("\n========== DATE RANGE ==========")

dates = con.execute(f"""
    SELECT
        MIN(tpep_pickup_datetime) AS earliest_pickup,
        MAX(tpep_pickup_datetime) AS latest_pickup,
        COUNT(*) FILTER (
            WHERE tpep_dropoff_datetime < tpep_pickup_datetime
        ) AS invalid_trip_dates
    FROM read_parquet('{FILE_PATH}')
""").fetchdf()

print(dates.to_string(index=False))

print("\n========== NULL VALUES ==========")

nulls = con.execute(f"""
    SELECT
        COUNT(*) FILTER (WHERE passenger_count IS NULL)
            AS missing_passengers,
        COUNT(*) FILTER (WHERE trip_distance IS NULL)
            AS missing_distance,
        COUNT(*) FILTER (WHERE total_amount IS NULL)
            AS missing_total_amount
    FROM read_parquet('{FILE_PATH}')
""").fetchdf()

print(nulls.to_string(index=False))

print("\n========== POLARS INSPECTION ==========")

df = pl.read_parquet(FILE_PATH)

print("Shape:", df.shape)
print("\nSchema:")
print(df.schema)

print("\nFirst 5 records:")
print(df.head(5))

con.close()

print("\nInspection completed successfully!")
