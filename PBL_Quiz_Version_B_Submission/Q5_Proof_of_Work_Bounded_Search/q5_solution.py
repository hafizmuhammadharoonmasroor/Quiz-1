#!/usr/bin/env python3
"""Q5: The bounded mining contest."""
import hashlib
import json
import time
import csv

def serialize_header(height: int, previous_hash: str, data: str, nonce: int) -> bytes:
    header = {
        "height": height,
        "previous_hash": previous_hash,
        "data": data,
        "nonce": nonce,
    }
    return json.dumps(header, sort_keys=True, separators=(",", ":")).encode("utf-8")

def mine_bounded(miner_name: str, height: int, previous_hash: str, data: str, difficulty: int, budget: int = 2048):
    target_prefix = "0" * difficulty
    nonce = 0
    round_num = 0
    rounds_log = []
    start_time = time.perf_counter()

    while True:
        round_num += 1
        round_start = nonce
        found = False
        for _ in range(budget):
            raw = serialize_header(height, previous_hash, data, nonce)
            digest_hex = hashlib.sha256(raw).hexdigest()
            if digest_hex.startswith(target_prefix):
                elapsed = time.perf_counter() - start_time
                total_attempts = nonce + 1
                rounds_log.append({
                    "round": round_num,
                    "nonce_range": f"{round_start}..{nonce}",
                    "status": "SUCCESS",
                    "winning_nonce": nonce,
                    "digest": digest_hex,
                })
                return {
                    "miner": miner_name,
                    "height": height,
                    "previous_hash": previous_hash,
                    "data": data,
                    "difficulty": difficulty,
                    "winning_nonce": nonce,
                    "digest": digest_hex,
                    "total_attempts": total_attempts,
                    "elapsed_sec": elapsed,
                    "rounds": rounds_log,
                }
            nonce += 1

        rounds_log.append({
            "round": round_num,
            "nonce_range": f"{round_start}..{nonce - 1}",
            "status": "EXHAUSTED_BUDGET",
            "winning_nonce": None,
            "digest": None,
        })

def verify_record(height: int, previous_hash: str, data: str, nonce: int, claimed_digest: str, difficulty: int):
    target_prefix = "0" * difficulty
    recomputed = hashlib.sha256(serialize_header(height, previous_hash, data, nonce)).hexdigest()
    meets_target_claimed = claimed_digest.startswith(target_prefix)
    matches_recomputed = (recomputed == claimed_digest)
    meets_target_recomputed = recomputed.startswith(target_prefix)
    full_valid = matches_recomputed and meets_target_recomputed
    return {
        "claimed_digest": claimed_digest,
        "recomputed_digest": recomputed,
        "claimed_meets_target": meets_target_claimed,
        "digest_matches_header": matches_recomputed,
        "recomputed_meets_target": meets_target_recomputed,
        "complete_verification_pass": full_valid,
    }

if __name__ == "__main__":
    print("=== PART (a): BOUNDED MINING AT DIFFICULTY 3 (BUDGET = 2048/ROUND) ===")
    res_a = mine_bounded("Miner A", height=8, previous_hash="parent-A", data="ISSUE E41", difficulty=3, budget=2048)
    res_b = mine_bounded("Miner B", height=8, previous_hash="parent-A", data="ISSUE E42", difficulty=3, budget=2048)

    for res in (res_a, res_b):
        print(f"\n{res['miner']} (data='{res['data']}', difficulty={res['difficulty']}):")
        for r in res["rounds"]:
            print(f"  Round {r['round']} [{r['nonce_range']}]: {r['status']}")
        print(f"  -> Winning Nonce: {res['winning_nonce']}")
        print(f"  -> Full Digest:   {res['digest']}")
        print(f"  -> Total Attempts:{res['total_attempts']}")
        print(f"  -> Elapsed Time:  {res['elapsed_sec']*1000:.3f} ms")

    print("\n=== PART (b): INDEPENDENT VERIFICATION & TAMPER TESTS ===")
    ver_a = verify_record(8, "parent-A", "ISSUE E41", res_a["winning_nonce"], res_a["digest"], 3)
    ver_b = verify_record(8, "parent-A", "ISSUE E42", res_b["winning_nonce"], res_b["digest"], 3)
    print("Verify Miner A original:", ver_a)
    print("Verify Miner B original:", ver_b)

    test1 = verify_record(8, "parent-B", "ISSUE E41", res_a["winning_nonce"], res_a["digest"], 3)
    print("Test Case 1 (previous_hash='parent-B', old nonce & digest):", test1)

    test2 = verify_record(8, "parent-A", "ISSUE E41", res_a["winning_nonce"], "0" * 64, 3)
    print("Test Case 2 (original header & nonce, digest='0'*64):", test2)

    print("\n=== PART (c): MINER A AT DIFFICULTY 4 ===")
    res_a_d4 = mine_bounded("Miner A (Diff 4)", height=8, previous_hash="parent-A", data="ISSUE E41", difficulty=4, budget=2048)
    print(f"Miner A (difficulty=4): rounds={len(res_a_d4['rounds'])}, winning_nonce={res_a_d4['winning_nonce']}, "
          f"attempts={res_a_d4['total_attempts']}, elapsed={res_a_d4['elapsed_sec']*1000:.3f} ms")
    print(f"Digest: {res_a_d4['digest']}")
    print(f"Comparison (Diff 3 vs Diff 4): nonce {res_a['winning_nonce']} vs {res_a_d4['winning_nonce']} "
          f"({res_a_d4['total_attempts'] / res_a['total_attempts']:.2f}x attempts)")

    with open("mining_results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Miner", "Data", "Difficulty", "Rounds_Used", "Winning_Nonce", "Total_Attempts", "Elapsed_ms", "Digest"])
        for res in (res_a, res_b, res_a_d4):
            w.writerow([
                res["miner"], res["data"], res["difficulty"], len(res["rounds"]),
                res["winning_nonce"], res["total_attempts"], f"{res['elapsed_sec']*1000:.3f}", res["digest"]
            ])
