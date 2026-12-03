"""Task 1: download NYPD complaints 2022-2024, clean and summarise them with Spark.

Run:  python t1_pipeline.py          (download is cached; re-runs only redo the Spark part)
Out:  outputs/neighbourhood_month.parquet, outputs/t1_summary.txt

TODO(team): needs Java 17 (+ winutils/HADOOP_HOME on Windows) and SOCRATA_APP_TOKEN in .env; not run yet. See TODO.md #1-#3.
"""
import os

from pyspark.sql import SparkSession, Window
from pyspark.sql import functions as F
from tqdm import tqdm

from common import BBOX, CACHE, OUT, ROOT, cached_request

URL = "https://data.cityofnewyork.us/resource/qgea-i56i.json"
# Only the fields we use. The demographic fields (susp_/vic_ race, sex, age) are never downloaded.
FIELDS = "cmplnt_num,cmplnt_fr_dt,rpt_dt,addr_pct_cd,boro_nm,ofns_desc,law_cat_cd,latitude,longitude"
PAGE = 50000
RAW = ROOT / "data" / "raw_incidents.parquet"

# Offence (ofns_desc) -> category. Checked in this order; anything unmatched is "other".
# Persons follows the FBI/NIBRS idea of crimes against a person (assault, robbery, sex offences,
# homicide, harassment, kidnapping); property covers theft, burglary, damage, fraud and trespass.
PERSONS = ["ASSAULT", "HARRASSMENT", "ROBBERY", "RAPE", "SEX CRIMES", "MURDER", "HOMICIDE",
           "KIDNAPPING", "OFFENSES AGAINST THE PERSON"]
PROPERTY = ["LARCENY", "BURGLAR", "THEFT", "MISCHIEF", "FRAUD", "FORGERY", "STOLEN PROPERTY",
            "ARSON", "TRESPASS", "UNAUTHORIZED USE OF A VEHICLE", "JOSTLING"]


def download():
    headers = {"X-App-Token": os.environ["SOCRATA_APP_TOKEN"]} if os.environ.get("SOCRATA_APP_TOKEN") else None
    where = "rpt_dt between '2022-01-01T00:00:00' and '2024-12-31T23:59:59'"
    # One count query (cached) so the progress bar knows the total.
    total, _, _ = cached_request("socrata_count", "GET", URL, params={"$select": "count(*)", "$where": where}, headers=headers)
    bar = tqdm(total=int(total[0]["count"]), unit=" rows", unit_scale=True, desc="Downloading NYPD complaints")
    offset = 0
    while True:
        params = {"$select": FIELDS, "$order": "cmplnt_num", "$where": where, "$limit": PAGE, "$offset": offset}
        rows, at, hit = cached_request("socrata_nypd", "GET", URL, params=params, headers=headers, timeout=300)
        bar.update(len(rows))
        bar.set_postfix_str(f"{'cache' if hit else 'live'} {at}")
        if len(rows) < PAGE:
            break
        offset += PAGE
    bar.close()


def main():
    download()
    spark = (SparkSession.builder.appName("safestay-t1")
             .config("spark.driver.memory", "4g").getOrCreate())

    # Raw: explode the cached API pages into rows and keep them as Parquet.
    pages = spark.read.option("multiLine", True).json(str(CACHE / "socrata_nypd"))
    raw = pages.select(F.explode("response").alias("r")).select("r.*")
    raw.write.mode("overwrite").parquet(str(RAW))
    df = spark.read.parquet(str(RAW))
    # The API writes missing values as the text "(null)".
    df = df.select([F.when(F.col(c) == "(null)", None).otherwise(F.col(c)).alias(c) for c in df.columns])

    counts = [("start", df.count())]

    def step(name, new):
        counts.append((name, new.count()))
        return new

    df = step("remove duplicate reports (cmplnt_num)", df.dropDuplicates(["cmplnt_num"]))
    df = df.withColumn("date", F.to_date(F.substring("cmplnt_fr_dt", 1, 10)))
    df = step("remove rows without an incident date", df.filter(F.col("date").isNotNull()))
    df = step("remove incident dates outside 2022-2024",
              df.filter(F.col("date").between("2022-01-01", "2024-12-31")))
    df = step("remove rows without a precinct", df.filter(F.col("addr_pct_cd").rlike(r"^\d+$")))
    df = df.withColumn("lat", F.col("latitude").cast("double")).withColumn("lon", F.col("longitude").cast("double"))
    df = step("remove rows without valid coordinates",
              df.filter(F.col("lat").isNotNull() & F.col("lon").isNotNull() & (F.col("lat") != 0)))
    s, w, n, e = BBOX
    df = step("keep only incidents inside New York City",
              df.filter(F.col("lat").between(s, n) & F.col("lon").between(w, e)))

    ofns = F.upper(F.coalesce(F.col("ofns_desc"), F.lit("")))
    df = (df.withColumn("neighbourhood", F.concat(F.lit("Precinct "), F.col("addr_pct_cd").cast("int")))
            .withColumn("year", F.year("date")).withColumn("month", F.month("date"))
            .withColumn("category", F.when(ofns.rlike("|".join(PERSONS)), "persons")
                        .when(ofns.rlike("|".join(PROPERTY)), "property").otherwise("other")))

    keys = ["neighbourhood", "year", "month"]
    totals = df.groupBy(keys).agg(
        F.count("*").alias("incidents"),
        F.sum((F.col("category") == "persons").cast("int")).alias("persons"),
        F.sum((F.col("category") == "property").cast("int")).alias("property"),
        F.sum((F.col("category") == "other").cast("int")).alias("other"))
    by_ofns = df.groupBy(keys + ["ofns_desc"]).count()
    rank = Window.partitionBy(keys).orderBy(F.desc("count"), "ofns_desc")
    top3 = (by_ofns.withColumn("rn", F.row_number().over(rank)).filter("rn <= 3")
            .groupBy(keys).agg(F.expr("array_join(transform(sort_array(collect_list(struct(rn, ofns_desc))), x -> x.ofns_desc), '; ')")
                               .alias("top_offenses")))
    summary = totals.join(top3, keys).orderBy(keys)
    summary.coalesce(1).write.mode("overwrite").parquet(str(OUT / "neighbourhood_month.parquet"))

    stats = df.agg(F.min("date"), F.max("date"), F.countDistinct("neighbourhood")).first()
    lines = ["Task 1 summary - NYPD Complaint Data Historic (qgea-i56i), reported 2022-01-01..2024-12-31", ""]
    for (name, c), (_, prev) in zip(counts, [counts[0]] + counts[:-1]):
        lines.append(f"{name:45s} rows={c:>9,d}  removed={prev - c:>8,d}")
    lines += ["", f"neighbourhoods (police precincts): {stats[2]}",
              f"incident date range: {stats[0]} to {stats[1]}",
              f"summary rows (neighbourhood x year x month): {summary.count()}", "",
              "Category mapping (ofns_desc contains ...):",
              "  persons:  " + ", ".join(PERSONS),
              "  property: " + ", ".join(PROPERTY),
              "  other:    everything else", "",
              "Offences per category:"]
    for r in df.groupBy("category", "ofns_desc").count().orderBy("category", F.desc("count")).collect():
        lines.append(f"  {r['category']:9s} {r['count']:>8,d}  {r['ofns_desc']}")
    (OUT / "t1_summary.txt").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines[:12]))
    spark.stop()


if __name__ == "__main__":
    main()
