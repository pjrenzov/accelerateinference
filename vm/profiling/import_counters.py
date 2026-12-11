"""Import the per-launch metric columns of an Nsight Compute raw-page CSV."""
import argparse
import csv
import hashlib
import re
from pathlib import Path
from raon_profile import connect, SCHEMA


def ingest(db, path, workload, at):
    if at < 0 or not workload.strip():
        raise ValueError("Supply the diagnostic workload and capture epoch milliseconds")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    with path.open(encoding="utf-8-sig", newline="") as source, db:
        reader = csv.DictReader(source)
        if not {"Kernel Name", "ID"}.issubset(reader.fieldnames or []):
            raise ValueError("Expected an Nsight Compute raw-page CSV")
        units = next(reader)
        if units["ID"] or units["Kernel Name"]:
            raise ValueError("Missing counter unit row")
        db.execute("INSERT OR IGNORE INTO counter_run(sha,at,workload) VALUES(?,?,?)",(digest,at,workload))
        run = db.execute("SELECT id FROM counter_run WHERE sha=?",(digest,)).fetchone()[0]
        db.execute("UPDATE counter_run SET at=?,workload=? WHERE id=?",(at,workload,run))
        db.execute("DELETE FROM counter_value WHERE run=?",(run,))
        columns = [key for key in units if re.match(r"^[a-zA-Z0-9]+__", key)]
        for row in reader:
            db.executemany("INSERT INTO counter_value VALUES(?,?,?,?,?,?)", (
                (run,row["ID"],row["Kernel Name"],key,units[key],row[key])
                for key in columns if row[key] and row["Kernel Name"]
            ))
        if not db.execute("SELECT 1 FROM counter_value WHERE run=? LIMIT 1",(run,)).fetchone():
            raise ValueError("No kernel counters found")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv",type=Path)
    parser.add_argument("--workload",required=True)
    parser.add_argument("--at-ms",required=True,type=int)
    args=parser.parse_args()
    db=connect()
    db.executescript(SCHEMA)
    ingest(db,args.csv,args.workload,args.at_ms)
