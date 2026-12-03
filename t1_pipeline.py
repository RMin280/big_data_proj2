"""Task 1: download NYPD complaints 2022-2024, clean and summarise them with Spark.

Run:  python t1_pipeline.py
Out:  outputs/neighbourhood_month.parquet, outputs/t1_summary.txt

TODO(team): write download() and main(). Needs Java 17 (+ winutils on Windows) and SOCRATA_APP_TOKEN.
See TODO.md B1.
"""
from common import ROOT

URL = "https://data.cityofnewyork.us/resource/qgea-i56i.json"  # NYPD Complaint Data Historic (Appendix A)
RAW = ROOT / "data" / "raw_incidents.parquet"  # git-ignored; must not go in the ZIP


def download():
    """Page through every report from 2022-01-01 to 2024-12-31 with $limit/$offset, caching each page.

    TODO(team): TODO.md B1 (ingest). Show progress with tqdm.
    """
    raise NotImplementedError


def main():
    """Spark: save raw Parquet, clean (counting rows removed per step), classify, summarise, write outputs.

    TODO(team): TODO.md B1 (clean / classify / summarise).
    """
    download()
    raise NotImplementedError


if __name__ == "__main__":
    main()
