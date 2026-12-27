"""LAB 1: kiểm tra Spark local và phép nhóm trước/sau khi đổi số nhóm."""

import ctypes
import json
import os
import platform
import subprocess
import sys
import time
from datetime import datetime, timezone

from pyspark.sql import functions as F

from common import ROOT, ensure_dirs, spark_session


ROW_COUNT = 10_000
GROUP_COUNTS = (5, 10)


def run_group_check(spark, group_count: int) -> dict:
    started_at = time.perf_counter()
    frame = spark.range(ROW_COUNT).withColumn(
        "group_id", (F.col("id") % group_count).cast("int")
    )
    row_count = frame.count()
    groups = [
        row.asDict()
        for row in frame.groupBy("group_id")
        .count()
        .orderBy("group_id")
        .collect()
    ]
    expected_count = ROW_COUNT // group_count
    expected_groups = [
        {"group_id": group_id, "count": expected_count}
        for group_id in range(group_count)
    ]
    if row_count != ROW_COUNT or groups != expected_groups:
        raise RuntimeError(
            f"Unexpected result for {group_count} groups: "
            f"{row_count} rows, groups={groups}"
        )

    return {
        "group_count": group_count,
        "rows": row_count,
        "rows_per_group": expected_count,
        "groups": groups,
        "partitions": frame.rdd.getNumPartitions(),
        "elapsed_seconds": round(time.perf_counter() - started_at, 3),
    }


def java_version() -> str:
    result = subprocess.run(
        ["java", "-version"],
        check=True,
        capture_output=True,
        text=True,
    )
    output = (result.stdout + result.stderr).strip()
    return output.splitlines()[0] if output else "Unknown"


def total_memory_bytes() -> int:
    if os.name == "nt":
        memory_kb = ctypes.c_ulonglong()
        if not ctypes.windll.kernel32.GetPhysicallyInstalledSystemMemory(
            ctypes.byref(memory_kb)
        ):
            raise OSError("Unable to read installed physical memory.")
        return memory_kb.value * 1024

    page_count = os.sysconf("SC_PHYS_PAGES")
    page_size = os.sysconf("SC_PAGE_SIZE")
    return page_count * page_size


def main() -> None:
    ensure_dirs()
    spark = spark_session("ADM-Lab1-Smoke")
    try:
        tests = [run_group_check(spark, count) for count in GROUP_COUNTS]
        for test in tests:
            print(
                f"groups={test['group_count']}, rows={test['rows']}, "
                f"rows/group={test['rows_per_group']}, "
                f"partitions={test['partitions']}, "
                f"elapsed={test['elapsed_seconds']}s"
            )
            print(test["groups"])

        report = {
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "os": platform.platform(),
            "processor": platform.processor(),
            "logical_processors": os.cpu_count(),
            "ram_total_bytes": total_memory_bytes(),
            "python_version": platform.python_version(),
            "pyspark_version": spark.version,
            "java_home": os.environ.get("JAVA_HOME"),
            "java_version": java_version(),
            "spark_master": spark.sparkContext.master,
            "default_parallelism": spark.sparkContext.defaultParallelism,
            "tests": tests,
        }
        output = ROOT / "reports" / "lab1_environment.json"
        output.write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        print(f"Environment evidence written to {output}")
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
