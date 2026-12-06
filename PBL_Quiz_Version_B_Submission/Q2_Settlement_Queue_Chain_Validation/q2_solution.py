#!/usr/bin/env python3
"""Q2: The settlement queue that cannot be trusted."""
import hashlib
import json
import copy
import csv

INITIAL_BALANCES = {"X": 55, "Y": 25, "Z": 20}

QUEUE = [
    {"id": "T1", "sender": "X", "receiver": "Y", "amount": 40, "nonce": 1},
    {"id": "T2", "sender": "X", "receiver": "Z", "amount": 20, "nonce": 2},
    {"id": "T3", "sender": "Y", "receiver": "Z", "amount": 50, "nonce": 1},
    {"id": "T4", "sender": "Z", "receiver": "X", "amount": 45, "nonce": 2},
    {"id": "T5", "sender": "Z", "receiver": "X", "amount": 45, "nonce": 1},
    {"id": "T6", "sender": "X", "receiver": "Z", "amount": 20, "nonce": 2},
    {"id": "T7", "sender": "Y", "receiver": "X", "amount": 15, "nonce": 1},
    {"id": "T8", "sender": "Y", "receiver": "X", "amount": 15, "nonce": 2},
]

def digest(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

def process_queue(tx_list):
    balances = dict(INITIAL_BALANCES)
    expected_nonce = {k: 1 for k in INITIAL_BALANCES}
    results = []
    accepted = []

    for tx in tx_list:
        s, r, amt, n = tx["sender"], tx["receiver"], tx["amount"], tx["nonce"]
        if not isinstance(amt, int) or isinstance(amt, bool) or amt <= 0:
            decision, reason = "REJECT", "Amount must be a positive integer"
        elif s not in balances or r not in balances:
            decision, reason = "REJECT", "Unknown endpoint"
        elif s == r:
            decision, reason = "REJECT", "Sender and receiver must be distinct"
        elif n != expected_nonce[s]:
            decision, reason = "REJECT", f"Invalid nonce: got {n}, expected {expected_nonce[s]}"
        elif balances[s] < amt:
            decision, reason = "REJECT", f"Insufficient funds: {s} has {balances[s]}, needs {amt}"
        else:
            balances[s] -= amt
            balances[r] += amt
            expected_nonce[s] += 1
            decision, reason = "ACCEPT", "Valid transfer"
            accepted.append(dict(tx))

        results.append({
            "id": tx["id"],
            "tx": f"{s}->{r} ({amt}, n={n})",
            "decision": decision,
            "reason": reason,
            "balances": dict(balances),
            "next_nonces": dict(expected_nonce),
        })
    return results, accepted, balances, expected_nonce

def make_block(height: int, prev_hash: str, transactions: list) -> dict:
    blk = {
        "height": height,
        "previous_hash": prev_hash,
        "transactions": copy.deepcopy(transactions),
    }
    blk["hash"] = digest(blk)
    return blk

def validate_chain(chain: list):
    for i, blk in enumerate(chain):
        body = {k: v for k, v in blk.items() if k != "hash"}
        if blk["hash"] != digest(body):
            return False, f"Block {i} (height {blk['height']}): stored hash does not match content digest"
        if i > 0 and blk["previous_hash"] != chain[i - 1]["hash"]:
            return False, f"Block {i} (height {blk['height']}): previous_hash mismatch with preceding block"
    return True, "Valid chain (all hashes and links intact)"

def replay_chain_from_genesis(chain: list):
    balances = dict(INITIAL_BALANCES)
    expected_nonce = {k: 1 for k in INITIAL_BALANCES}
    for i, blk in enumerate(chain):
        if i == 0:
            continue
        for tx in blk["transactions"]:
            s, r, amt, n = tx["sender"], tx["receiver"], tx["amount"], tx["nonce"]
            if n != expected_nonce[s]:
                return False, f"Block {i} tx {tx['id']}: nonce mismatch (got {n}, expected {expected_nonce[s]})"
            if balances[s] < amt:
                return False, f"Block {i} tx {tx['id']}: insufficient funds ({s} has {balances[s]}, needs {amt})"
            balances[s] -= amt
            balances[r] += amt
            expected_nonce[s] += 1
    return True, f"Replay valid; final balances={balances}, next_nonces={expected_nonce}"

if __name__ == "__main__":
    print("=== PART (a): ORIGINAL QUEUE EXECUTION ===")
    orig_res, orig_acc, orig_bal, orig_nonces = process_queue(QUEUE)
    for r in orig_res:
        print(f"{r['id']} [{r['tx']}]: {r['decision']} ({r['reason']}) | Balances={r['balances']} | NextNonces={r['next_nonces']}")

    swapped_queue = copy.deepcopy(QUEUE)
    swapped_queue[3], swapped_queue[4] = swapped_queue[4], swapped_queue[3]  # Exchange T4 and T5

    print("\n=== PART (a): SWAPPED QUEUE (T4 <-> T5 EXCHANGED) ===")
    swap_res, swap_acc, swap_bal, swap_nonces = process_queue(swapped_queue)
    for r in swap_res:
        print(f"{r['id']} [{r['tx']}]: {r['decision']} ({r['reason']}) | Balances={r['balances']} | NextNonces={r['next_nonces']}")

    with open("queue_comparison.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Run", "Step", "ID", "Transfer", "Decision", "Reason", "X_Bal", "Y_Bal", "Z_Bal", "Next_Nonces"])
        for run_name, res_list in [("Original", orig_res), ("Swapped_T4_T5", swap_res)]:
            for idx, r in enumerate(res_list, 1):
                w.writerow([
                    run_name, idx, r["id"], r["tx"], r["decision"], r["reason"],
                    r["balances"]["X"], r["balances"]["Y"], r["balances"]["Z"], json.dumps(r["next_nonces"])
                ])

    print("\n=== PART (b): BLOCKCHAIN CONSTRUCTION & STRUCTURAL MUTATION TESTS ===")
    acc_ids = {t["id"]: t for t in orig_acc}
    b0 = make_block(0, "0" * 64, [{"genesis": True}])
    b1 = make_block(1, b0["hash"], [acc_ids[tid] for tid in ["T1", "T2", "T3"] if tid in acc_ids])
    b2 = make_block(2, b1["hash"], [acc_ids[tid] for tid in ["T4", "T5", "T6"] if tid in acc_ids])
    b3 = make_block(3, b2["hash"], [acc_ids[tid] for tid in ["T7", "T8"] if tid in acc_ids])
    chain = [b0, b1, b2, b3]

    print("Original chain validation:", validate_chain(chain))

    chain_no_b2 = [copy.deepcopy(b0), copy.deepcopy(b1), copy.deepcopy(b3)]
    print("Copy (i) Block 2 removed:", validate_chain(chain_no_b2))

    chain_swapped_12 = [copy.deepcopy(b0), copy.deepcopy(b2), copy.deepcopy(b1), copy.deepcopy(b3)]
    print("Copy (ii) Blocks 1 & 2 swapped:", validate_chain(chain_swapped_12))

    print("\n=== PART (c): REPLAY ATTACK INSIDE BLOCK 3 WITH RECOMPUTED HASH ===")
    chain_replay_b3 = copy.deepcopy(chain)
    first_accepted = copy.deepcopy(orig_acc[0])  # T1
    chain_replay_b3[3]["transactions"].append(first_accepted)
    body3 = {k: v for k, v in chain_replay_b3[3].items() if k != "hash"}
    chain_replay_b3[3]["hash"] = digest(body3)

    print("Hash-link validation on Copy (c):", validate_chain(chain_replay_b3))
    print("State-transition replay from genesis on Copy (c):", replay_chain_from_genesis(chain_replay_b3))
