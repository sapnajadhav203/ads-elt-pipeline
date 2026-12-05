"""Delete the throw-away datasets created by a PR's dbt CI run.

usage: python scripts/drop_ci_datasets.py ci_pr_42
Drops <prefix>_staging and <prefix>_analytics. Refuses anything not prefixed `ci_`.
"""
import os
import sys

from google.cloud import bigquery


def main(prefix: str) -> None:
    if not prefix.startswith("ci_"):
        raise SystemExit("refusing to drop datasets that do not start with 'ci_'")
    client = bigquery.Client(project=os.environ["GCP_PROJECT_ID"])
    for suffix in ("staging", "analytics"):
        ds = f"{client.project}.{prefix}_{suffix}"
        client.delete_dataset(ds, delete_contents=True, not_found_ok=True)
        print(f"dropped {ds}")


if __name__ == "__main__":
    main(sys.argv[1])
