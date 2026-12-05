"""BigQuery loader: idempotent, partition-overwrite load jobs.

Load jobs (not streaming inserts) are used on purpose:
  * they are free in the BigQuery sandbox / free tier
  * writing to a partition decorator with WRITE_TRUNCATE makes every run
    idempotent: re-running a date replaces that day's partition.
"""
from __future__ import annotations

import datetime as dt
import logging

from google.cloud import bigquery

from .config import Settings

log = logging.getLogger("ads_elt")

# Lineage columns appended to every raw table
METADATA_COLUMNS: list[tuple[str, str]] = [
    ("_report_date", "DATE"),
    ("_source", "STRING"),
    ("_batch_id", "STRING"),
    ("_ingested_at", "TIMESTAMP"),
]


class BigQueryLoader:
    def __init__(self, settings: Settings, client: bigquery.Client | None = None):
        self.s = settings
        self.client = client or bigquery.Client(
            project=settings.project, location=settings.location
        )

    def ensure_dataset(self) -> None:
        ds = bigquery.Dataset(f"{self.s.project}.{self.s.raw_dataset}")
        ds.location = self.s.location
        self.client.create_dataset(ds, exists_ok=True)

    def load(
        self,
        table: str,
        columns: list[tuple[str, str]],
        rows: list[dict],
        report_date: dt.date,
    ) -> int:
        if not rows:
            log.warning("No rows for %s on %s - skipping load", table, report_date)
            return 0

        self.ensure_dataset()
        schema = [bigquery.SchemaField(n, t) for n, t in columns + METADATA_COLUMNS]
        table_id = f"{self.s.project}.{self.s.raw_dataset}.{table}${report_date:%Y%m%d}"
        job_config = bigquery.LoadJobConfig(
            schema=schema,
            source_format=bigquery.SourceFormat.NEWLINE_DELIMITED_JSON,
            write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
            time_partitioning=bigquery.TimePartitioning(
                type_=bigquery.TimePartitioningType.DAY, field="_report_date"
            ),
            # allows new columns to be added to an existing raw table (schema drift)
            schema_update_options=[bigquery.SchemaUpdateOption.ALLOW_FIELD_ADDITION],
        )
        job = self.client.load_table_from_json(rows, table_id, job_config=job_config)
        job.result()
        log.info("Loaded %d rows into %s", len(rows), table_id)
        return len(rows)
