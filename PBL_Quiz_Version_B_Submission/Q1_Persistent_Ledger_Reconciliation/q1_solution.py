#!/usr/bin/env python3
"""Q1: The disputed equipment custody ledger."""
import sqlite3
import csv
import json
from pathlib import Path

OFFICIAL_ROWS = [
    (1, "ISSUE", "E11", "Ali", "Custodian"),
    (2, "ISSUE", "E12", "Sara", "Custodian"),
    (3, "RETURN", "E11", "Ali", "Custodian"),
    (4, "ISSUE", "E11", "Noor", "Custodian"),
    (5, None, None, None, None),
    (6, "RETURN", "E12", "Sara", "Custodian"),
]

REPLICA_ROWS = [
    (1, "ISSUE", "E11", "Ali", "Custodian"),
    (2, "ISSUE", "E12", "Sara", "Assistant"),
    (3, None, None, None, None),
    (4, "ISSUE", "E11", "Noor", "Custodian"),
    (5, "RETURN", "E12", "Sara", "Custodian"),
    (6, "RETURN", "E12", "Ali", "Custodian"),
]

def store_and_export(db_path: str, csv_path: str, rows: list):
    con = sqlite3.connect(db_path)
    con.execute("DROP TABLE IF EXISTS custody_events")
    con.execute("""
        CREATE TABLE custody_events (
            seq INTEGER PRIMARY KEY,
            event TEXT,
            asset TEXT,
            borrower TEXT,
            authority TEXT
        )
    """)
    con.executemany(
        "INSERT INTO custody_events(seq, event, asset, borrower, authority) VALUES (?, ?, ?, ?, ?)",
        rows
    )
    con.commit()
    fetched = con.execute(
        "SELECT seq, event, asset, borrower, authority FROM custody_events ORDER BY seq"
    ).fetchall()
    con.close()

    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["seq", "event", "asset", "borrower", "authority"])
        for r in fetched:
            w.writerow([r[0]] + [x if x is not None else "-" for x in r[1:]])
    return fetched

def reconcile(official_rows, replica_rows):
    report = []
    for off, rep in zip(official_rows, replica_rows):
        seq = off[0]
        off_rec = off[1:]
        rep_rec = rep[1:]
        off_present = off_rec[0] is not None
        rep_present = rep_rec[0] is not None

        if off_present and rep_present:
            if off_rec == rep_rec:
                status = "MATCH"
                detail = "Identical record"
            else:
                diffs = []
                fields = ["event", "asset", "borrower", "authority"]
                for fname, ov, rv in zip(fields, off_rec, rep_rec):
                    if ov != rv:
                        diffs.append(f"{fname}: official={ov} vs replica={rv}")
                status = "CONFLICT"
                detail = "; ".join(diffs)
        elif off_present and not rep_present:
            status = "MISSING_IN_REPLICA"
            detail = f"Official has {'/'.join(off_rec)}, replica has '-'"
        elif not off_present and rep_present:
            status = "EXTRA_IN_REPLICA"
            detail = f"Official has '-', replica has {'/'.join(rep_rec)}"
        else:
            status = "BOTH_ABSENT"
            detail = "No record in either ledger"

        report.append({
            "seq": seq,
            "official": "/".join(off_rec) if off_present else "-",
            "replica": "/".join(rep_rec) if rep_present else "-",
            "status": status,
            "detail": detail
        })
    return report

def replay(rows):
    custody = {}  # asset -> current borrower or None
    log = []
    for seq, event, asset, borrower, authority in rows:
        if event is None:
            log.append({"seq": seq, "record": "-", "decision": "SKIP", "reason": "Absent record (-)"})
            continue
        rec_str = f"{event}/{asset}/{borrower}/{authority}"
        if authority != "Custodian":
            log.append({"seq": seq, "record": rec_str, "decision": "REJECT", "reason": f"Unauthorized authority '{authority}' (only Custodian allowed)"})
            continue
        if event == "ISSUE":
            current = custody.get(asset)
            if current is not None:
                log.append({"seq": seq, "record": rec_str, "decision": "REJECT", "reason": f"Asset {asset} already issued to {current}"})
            else:
                custody[asset] = borrower
                log.append({"seq": seq, "record": rec_str, "decision": "ACCEPT", "reason": f"{asset} issued to {borrower}"})
        elif event == "RETURN":
            current = custody.get(asset)
            if current is None:
                log.append({"seq": seq, "record": rec_str, "decision": "REJECT", "reason": f"Asset {asset} is not currently issued"})
            elif current != borrower:
                log.append({"seq": seq, "record": rec_str, "decision": "REJECT", "reason": f"Borrower mismatch: {asset} held by {current}, not {borrower}"})
            else:
                custody[asset] = None
                log.append({"seq": seq, "record": rec_str, "decision": "ACCEPT", "reason": f"{asset} returned by {borrower}"})
        else:
            log.append({"seq": seq, "record": rec_str, "decision": "REJECT", "reason": f"Unknown event '{event}'"})
    final_state = {k: (v if v is not None else "AVAILABLE") for k, v in sorted(custody.items())}
    return log, final_state

if __name__ == "__main__":
    off_rows = store_and_export("official_custody.sqlite", "official_custody.csv", OFFICIAL_ROWS)
    rep_rows = store_and_export("department_replica.sqlite", "department_replica.csv", REPLICA_ROWS)

    rec_report = reconcile(off_rows, rep_rows)
    with open("reconciliation_report.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["seq", "official", "replica", "status", "detail"])
        w.writeheader()
        w.writerows(rec_report)

    print("=== PART (a): RECONCILIATION REPORT ===")
    for r in rec_report:
        print(f"Seq {r['seq']}: [{r['status']}] Official={r['official']} | Replica={r['replica']} -> {r['detail']}")

    off_log, off_final = replay(off_rows)
    rep_log, rep_final = replay(rep_rows)

    print("\n=== PART (b): REPLAY OFFICIAL LEDGER ===")
    for entry in off_log:
        print(f"Seq {entry['seq']} ({entry['record']}): {entry['decision']} - {entry['reason']}")
    print("Final Official Custody:", off_final)

    print("\n=== PART (b): REPLAY DEPARTMENT REPLICA ===")
    for entry in rep_log:
        print(f"Seq {entry['seq']} ({entry['record']}): {entry['decision']} - {entry['reason']}")
    print("Final Replica Custody:", rep_final)

    with open("replay_comparison.json", "w", encoding="utf-8") as f:
        json.dump({
            "official_replay": off_log,
            "official_final_custody": off_final,
            "replica_replay": rep_log,
            "replica_final_custody": rep_final
        }, f, indent=2)
