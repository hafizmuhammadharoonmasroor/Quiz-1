#!/usr/bin/env python3
"""Q3: Two manifests, one disputed commitment."""
import hashlib
import subprocess
import json
import csv
from pathlib import Path

MANIFEST_1 = ["ISSUE E21", "ISSUE E22", "RETURN E21", "ISSUE E23", "RETURN E22"]
MANIFEST_2 = ["ISSUE E21", "ISSUE E22", "RETURN E21", "ISSUE E23", "RETURN E22", "RETURN E22"]
MANIFEST_3 = ["ISSUE E22", "ISSUE E21", "RETURN E21", "ISSUE E23", "RETURN E22"]  # swapped first two

def h_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()

def lab03_merkle_levels(leaves: list):
    """Build full Merkle levels using Lab 03 convention (duplicate last node when odd)."""
    levels = []
    row = [h_bytes(x.encode("utf-8")) for x in leaves]
    levels.append(list(row))
    while len(row) > 1:
        padded = list(row)
        if len(padded) % 2 == 1:
            padded.append(padded[-1])
        next_row = [
            h_bytes(bytes.fromhex(padded[i]) + bytes.fromhex(padded[i + 1]))
            for i in range(0, len(padded), 2)
        ]
        levels.append(next_row)
        row = next_row
    return levels, row[0]

def revised_commitment(records: list) -> str:
    """
    Domain-separated, length-prefixed, position-bound commitment:
    Commits to total record count, 0-based index, byte length of each record,
    and uses distinct domain tags (0x00 for leaf, 0x01 for internal node) without silent odd duplication.
    """
    n = len(records)
    leaf_hashes = []
    for idx, rec in enumerate(records):
        raw = rec.encode("utf-8")
        # Leaf domain tag 0x00 + total count (8B) + index (8B) + record len (8B) + record bytes
        leaf_preimage = (
            b"\x00"
            + n.to_bytes(8, "big")
            + idx.to_bytes(8, "big")
            + len(raw).to_bytes(8, "big")
            + raw
        )
        leaf_hashes.append(hashlib.sha256(leaf_preimage).digest())

    row = leaf_hashes
    while len(row) > 1:
        next_row = []
        for i in range(0, len(row), 2):
            if i + 1 < len(row):
                node_preimage = b"\x01" + row[i] + row[i + 1]
                next_row.append(hashlib.sha256(node_preimage).digest())
            else:
                # Promote odd node with domain-separated single-child tag 0x02 instead of duplicating
                node_preimage = b"\x02" + row[i]
                next_row.append(hashlib.sha256(node_preimage).digest())
        row = next_row

    # Final root binds total count explicitly as well
    final_digest = hashlib.sha256(b"\x03" + n.to_bytes(8, "big") + row[0]).hexdigest()
    return final_digest

if __name__ == "__main__":
    print("=== PART (a): LAB 03 MERKLE TREES FOR MANIFEST 1 (5) vs MANIFEST 2 (6) ===")
    lvl1, root1 = lab03_merkle_levels(MANIFEST_1)
    lvl2, root2 = lab03_merkle_levels(MANIFEST_2)

    print("Manifest 1 (5 items):", MANIFEST_1)
    for d, nodes in enumerate(lvl1):
        print(f"  Level {d} ({len(nodes)} nodes): {nodes}")
    print("  Root 1:", root1)

    print("\nManifest 2 (6 items):", MANIFEST_2)
    for d, nodes in enumerate(lvl2):
        print(f"  Level {d} ({len(nodes)} nodes): {nodes}")
    print("  Root 2:", root2)

    print(f"\nRoots identical? {root1 == root2}")

    print("\n=== PART (b): LF vs CRLF LINE-ENDING COMPARISON ===")
    second_rec = MANIFEST_1[1]  # "ISSUE E22"
    lf_path = Path("record2_lf.txt")
    crlf_path = Path("record2_crlf.txt")
    lf_path.write_bytes((second_rec + "\n").encode("utf-8"))
    crlf_path.write_bytes((second_rec + "\r\n").encode("utf-8"))

    py_lf = h_bytes(lf_path.read_bytes())
    py_crlf = h_bytes(crlf_path.read_bytes())

    linux_lf = subprocess.check_output(["sha256sum", str(lf_path)], text=True).split()[0]
    linux_crlf = subprocess.check_output(["sha256sum", str(crlf_path)], text=True).split()[0]

    bit_diff = (int(py_lf, 16) ^ int(py_crlf, 16)).bit_count()
    print(f"LF file   | Python: {py_lf} | sha256sum: {linux_lf} | Match: {py_lf == linux_lf}")
    print(f"CRLF file | Python: {py_crlf} | sha256sum: {linux_crlf} | Match: {py_crlf == linux_crlf}")
    print(f"Bit difference between LF and CRLF digests: {bit_diff} out of 256 bits")

    print("\n=== PART (c): REVISED COMMITMENT SCHEME ===")
    c1 = revised_commitment(MANIFEST_1)
    c2 = revised_commitment(MANIFEST_2)
    c3 = revised_commitment(MANIFEST_3)
    print("Manifest 1 (5 records) commitment:", c1)
    print("Manifest 2 (6 records) commitment:", c2)
    print("Manifest 3 (swapped 1&2) commitment:", c3)
    print("All three commitments distinct?", len({c1, c2, c3}) == 3)

    with open("merkle_and_commitments.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Manifest", "Record_Count", "Records", "Lab03_Merkle_Root", "Revised_Commitment"])
        w.writerow(["Manifest_1", len(MANIFEST_1), " | ".join(MANIFEST_1), root1, c1])
        w.writerow(["Manifest_2", len(MANIFEST_2), " | ".join(MANIFEST_2), root2, c2])
        w.writerow(["Manifest_3_Swapped", len(MANIFEST_3), " | ".join(MANIFEST_3), lab03_merkle_levels(MANIFEST_3)[1], c3])
