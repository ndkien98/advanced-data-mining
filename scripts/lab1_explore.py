"""Inspect the Bike Sharing CSV with a local Spark DataFrame."""

import json

from common import ROOT, spark_session


DATA_PATH = ROOT / "data" / "raw" / "hour.csv"
REPORT_PATH = ROOT / "reports" / "lab1_exploration.json"
SUMMARY_COLUMNS = ("temp", "hum", "windspeed", "cnt")


def main() -> None:
    if not DATA_PATH.is_file():
        raise FileNotFoundError(
            f"Input data not found: {DATA_PATH}. "
            "Run scripts/generate_data.py or place the UCI hour.csv there."
        )

    spark = spark_session("Lab1-BikeSharing-Exploration")
    try:
        frame = spark.read.csv(str(DATA_PATH), header=True, inferSchema=True)
        frame.printSchema()
        frame.show(10, truncate=False)
        row_count = frame.count()
        column_count = len(frame.columns)
        print("Number of rows:", row_count)
        print("Number of columns:", column_count)

        statistics = frame.select(*SUMMARY_COLUMNS).describe()
        statistics.show()
        result = {
            "input": str(DATA_PATH.relative_to(ROOT)),
            "rows": row_count,
            "columns": column_count,
            "schema": [
                {
                    "name": field.name,
                    "type": field.dataType.simpleString(),
                    "nullable": field.nullable,
                }
                for field in frame.schema.fields
            ],
            "sample": [row.asDict(recursive=True) for row in frame.limit(10).collect()],
            "descriptive_statistics": [
                row.asDict(recursive=True) for row in statistics.collect()
            ],
        }
        REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
        REPORT_PATH.write_text(
            json.dumps(result, indent=2, ensure_ascii=False, default=str) + "\n",
            encoding="utf-8",
        )
        print(f"Exploration evidence written to {REPORT_PATH}")
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
