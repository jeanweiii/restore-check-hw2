import csv
import hashlib
import shutil
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "output"


def save(name, header, rows):
    with (OUT / name).open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header.split())
        writer.writerows(rows)


def inspect(folder, case, reference):
    backup = folder / "backup.db"
    restored = folder / "restored.db"
    changes = {10: 1, 11: -1} if case == "offset" else {}
    with closing(sqlite3.connect(backup)) as db:
        db.execute("CREATE TABLE orders(id INTEGER PRIMARY KEY, amount INTEGER)")
        rows = [(i, value + changes.get(i, 0)) for i, value in reference.items()]
        db.executemany("INSERT INTO orders VALUES (?, ?)", rows)
        db.commit()

    digest = hashlib.sha256(backup.read_bytes()).hexdigest()
    shutil.copyfile(backup, restored)
    copied = hashlib.sha256(restored.read_bytes()).hexdigest()
    with closing(sqlite3.connect(restored.as_uri() + "?mode=ro", uri=True)) as db:
        integrity = db.execute("PRAGMA integrity_check").fetchone()[0]
        query = "SELECT COUNT(*), SUM(amount) FROM orders"
        count, total = db.execute(query).fetchone()
        actual = dict(db.execute("SELECT id, amount FROM orders"))

    keys = sorted(reference.keys() | actual.keys())
    diff = [(case, i, reference.get(i), actual.get(i)) for i in keys
            if i not in actual or i not in reference or reference[i] != actual[i]]
    ok = digest == copied and integrity == "ok" and (count, total) == (100, 50500)
    before = "PASS" if ok else "FAIL"
    after = "PASS" if ok and not diff else "FAIL"
    row = (case, count, total, integrity, before, after, len(diff), digest, copied)
    print(case, count, total, integrity, before, after, len(diff))
    for item in diff:
        print("difference", *item)
    return row, diff


def main():
    OUT.mkdir(exist_ok=True)
    with (ROOT / "reference.csv").open(encoding="utf-8") as f:
        rows = [(int(r["id"]), int(r["amount"])) for r in csv.DictReader(f)]
    if rows != [(i, 10 * i) for i in range(1, 101)]:
        raise ValueError("Unexpected reference data")
    results, differences = [], []
    for case in ("normal", "offset"):
        with TemporaryDirectory() as tmp:
            row, diff = inspect(Path(tmp).resolve(), case, dict(rows))
        results.append(row)
        differences.extend(diff)
    fields = "case count total integrity before after errors backup_sha256 copy_sha256"
    save("results.csv", fields, results)
    save("differences.csv", "case id expected actual", differences)
    expected = [("offset", 10, 100, 101), ("offset", 11, 110, 109)]
    verdicts = [r[4:7] for r in results]
    if differences != expected or verdicts != [("PASS", "PASS", 0), ("PASS", "FAIL", 2)]:
        raise AssertionError("Unexpected validation result")
    print("Verified 2 cases and 2 differences")


if __name__ == "__main__":
    main()
