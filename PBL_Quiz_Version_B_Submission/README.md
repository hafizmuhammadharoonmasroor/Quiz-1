# Introduction to Blockchain — Practical Assessment (PBL Quiz | Version B)

**Total Marks:** 50 | **Labs Covered:** Labs 01–05 | **Environment:** Python 3 & Ubuntu/Debian Linux

---

## Repository & Submission Structure

```text
PBL_Quiz_Version_B_Submission/
├── README.md
├── Q1_Persistent_Ledger_Reconciliation/
│   ├── q1_solution.py
│   ├── official_custody.sqlite
│   ├── official_custody.csv
│   ├── department_replica.sqlite
│   ├── department_replica.csv
│   ├── reconciliation_report.csv
│   ├── replay_comparison.json
│   └── terminal_output.txt
├── Q2_Settlement_Queue_Chain_Validation/
│   ├── q2_solution.py
│   ├── queue_comparison.csv
│   └── terminal_output.txt
├── Q3_SHA256_and_Merkle_Commitments/
│   ├── q3_solution.py
│   ├── record2_lf.txt
│   ├── record2_crlf.txt
│   ├── merkle_and_commitments.csv
│   └── terminal_output.txt
├── Q4_UDP_Propagation_Silent_Link/
│   ├── q4_solution.py
│   ├── peer_histories.csv
│   └── terminal_output.txt
└── Q5_Proof_of_Work_Bounded_Search/
    ├── q5_solution.py
    ├── mining_results.csv
    └── terminal_output.txt
```

---

## Q1. The Disputed Equipment Custody Ledger (10 Marks)

### Execution
```bash
cd Q1_Persistent_Ledger_Reconciliation
python3 q1_solution.py
```

### Findings
- **Part (a) Reconciliation:**
  - **Seq 1 & Seq 4:** Exact `MATCH` between Official and Replica ledgers.
  - **Seq 2:** `CONFLICT` on authority (`Custodian` vs `Assistant`).
  - **Seq 3:** `MISSING_IN_REPLICA` (`RETURN/E11/Ali/Custodian` absent in replica).
  - **Seq 5:** `EXTRA_IN_REPLICA` (`RETURN/E12/Sara/Custodian` present in replica, absent in official).
  - **Seq 6:** `CONFLICT` on borrower (`Sara` vs `Ali` for `RETURN/E12`).
- **Part (b) Independent Replay:**
  - **Official Ledger:** Accepts Seq 1, 2, 3, 4, 6 (skips absent Seq 5). Final custody: **`E11 -> Noor`**, **`E12 -> AVAILABLE`**.
  - **Department Replica:** Accepts Seq 1 (`E11 -> Ali`). Rejects Seq 2 (unauthorized `Assistant`), Seq 4 (`E11` still held by `Ali` because Seq 3 return was missing), Seq 5 (`E12` never issued), and Seq 6 (`E12` never issued). Final custody: **`E11 -> Ali`** (`E12` never issued).
- **Part (c) Official Custody & Authority Label Justification:**
  - The authoritative custody state is **`E11` held by `Noor`** and **`E12` `AVAILABLE`**.
  - A matching `"Custodian"` string in an unauthenticated replica (such as Seq 5 or Seq 6) **does not** prove genuine authorization. Without cryptographic signatures (e.g., digital signatures backed by a Custodian's private key) or tamper-evident consensus, any party with write access to the replica file can fabricate or copy the `"Custodian"` label.

---

## Q2. The Settlement Queue That Cannot Be Trusted (10 Marks)

### Execution
```bash
cd Q2_Settlement_Queue_Chain_Validation
python3 q2_solution.py
```

### Findings
- **Part (a) Queue Processing (`X=55, Y=25, Z=20`):**
  - **Original Order (`T1..T8`):** Accepts `T1` (`X:15, Y:65, Z:20`), rejects `T2` (insufficient funds: `X` has 15 < 20), accepts `T3` (`X:15, Y:15, Z:70`), rejects `T4` (nonce 2 != expected 1), accepts `T5` (`X:60, Y:15, Z:25`), accepts `T6` (`X:40, Y:15, Z:45`), rejects `T7` (nonce 1 != expected 2), and accepts `T8` (`X:55, Y:0, Z:45`). Final balances: **`X=55, Y=0, Z=45`**; next nonces: **`X=3, Y=3, Z=2`**.
  - **Swapped Order (`T4` and `T5` exchanged):** `T5` (nonce 1) now executes before `T4` (nonce 2) and succeeds, leaving `Z=25`. When `T4` runs next, its nonce (2) is now valid, **but it is still rejected for insufficient funds** (`Z` has 25 < 45). Both runs end with identical final balances (`X=55, Y=0, Z=45`) and next nonces (`X=3, Y=3, Z=2`).
- **Part (b) Structural Chain Mutations:**
  - **Original Chain:** Passes (`True`).
  - **Copy (i) Block 2 removed:** Fails at **Block 2 (height 3)** because its `previous_hash` points to removed Block 2 rather than Block 1's hash.
  - **Copy (ii) Blocks 1 & 2 swapped:** Fails at **Block 1 (height 2)** because its `previous_hash` points to Block 1 rather than Genesis (`Block 0`).
- **Part (c) Replay Inside Block 3 with Recomputed Hash:**
  - **Hash-link validation (`validate_chain`) passes (`True`)** because every block's internal digest matches its modified body and all `previous_hash` pointers remain intact.
  - **State-transition replay from genesis fails (`False`)** at Block 3 (`T1` replayed) because `X`'s nonce is already `3` (not `1`). This demonstrates that structural hash-linking alone guarantees **data integrity**, not **semantic/ledger validity**—full state execution rules must also be enforced.

---

## Q3. Two Manifests, One Disputed Commitment (10 Marks)

### Execution
```bash
cd Q3_SHA256_and_Merkle_Commitments
python3 q3_solution.py
```

### Findings
- **Part (a) Merkle Root Collision on Different Lengths:**
  - **Manifest 1 (5 records)** and **Manifest 2 (6 records, duplicating `"RETURN E22"`)** produce the **exact same Merkle root**: `7b639699bad1463c11df6818b291fa0f951041d0508e91c7f57a7cf7f0de416f`.
  - Under Lab 03's odd-leaf padding rule, a 5-leaf layer duplicates its 5th leaf (`RETURN E22`), creating the exact same 6-node Level 0 layer as a 6-record manifest whose 6th element is `"RETURN E22"`.
  - **Consequence:** An auditor relying solely on the Merkle root cannot distinguish whether `"RETURN E22"` occurred once or twice (a second-preimage/length-ambiguity vulnerability).
- **Part (b) LF vs. CRLF Line Endings:**
  - `"ISSUE E22\n"` (LF): `6f0882878acbf4327231c83d0389bc8d8ad2ef1c39efef263ad29ca0967fba46`
  - `"ISSUE E22\r\n"` (CRLF): `d117ff8286c3080970eae6b1bab4d8102c7ad09920196463a0eb47f4a83eb107`
  - Both Python `hashlib` and Linux `sha256sum` match identically, differing by **126 out of 256 bits** (avalanche effect).
- **Part (c) Revised Commitment Scheme:**
  - By prefixing domain separation tags (`0x00` leaf, `0x01` internal pair, `0x02` odd single-child promotion without duplication, `0x03` root finalization) along with **total record count**, **0-based record index**, and **byte length**, all three manifests yield distinct commitments:
    - Manifest 1 (5 records): `b50a1c5ce3d47ae212b52a14f31d1c2d49af64e5fd35b6c646314f80ec4a6efb`
    - Manifest 2 (6 records): `40eeef4bcda80778919f639a61e1dc54f2689cc6e89f83ef3fc4df0c04ce55b6`
    - Manifest 3 (swapped first 2): `8ec3c24087794460bfee7c5d46f38f3ae8d24fdfbce758696d8da736214be583`

---

## Q4. The Peer Network with a Silent Link (10 Marks)

### Execution
```bash
cd Q4_UDP_Propagation_Silent_Link
python3 q4_solution.py
```

### Findings
- **Part (a) Ordered Receipt Histories (`M1..M8`):**
  - `P0`: `['ISSUE E31', 'RETURN E31', 'ISSUE E32']`
  - `P1`: `['ISSUE E31', 'RETURN E31', 'ISSUE E32']`
  - `P2`: `['ISSUE E31', 'ISSUE E32']` *(missed `RETURN E31` while `P1->P2` was silent)*
  - `P3`: `['ISSUE E31', 'RETURN E31', 'ISSUE E32']`
  - (`M6` rejected at `P0` due to SHA-256 ID mismatch; `M8` rejected at `P2` due to missing `id` field.)
- **Part (b) Omitting `M2` + Post-`M8` Recovery Injection of `M1` at `P2`:**
  - **Before final injection:** `P0, P1` have `['ISSUE E31', 'RETURN E31', 'ISSUE E32']`, `P2` has `['ISSUE E32']`, and `P3` has `['RETURN E31', 'ISSUE E32']`.
  - **After injecting `M1` at `P2`:** `P2` becomes `['ISSUE E32', 'ISSUE E31']`, `P3` becomes `['RETURN E31', 'ISSUE E32', 'ISSUE E31']`, while `P0` and `P1` ignore it as duplicate.
  - **Assessment:** Restoring the `P1->P2` link alone **does not** recover missed events because UDP is stateless/fire-and-forget and `P1` already processed and dropped forwarding `M1` and `M3` before `M4`. Recovery requires anti-entropy/gossip sync or explicit re-injection.
- **Part (c) Identical ID Sets vs. Event Order & Ledger State:**
  - **No.** In Part (b) after the final injection, all four peers hold the **exact same set of accepted IDs** (`{'ISSUE E31', 'RETURN E31', 'ISSUE E32'}`), yet their arrival orders differ (`P0/P1` see `ISSUE E31 -> RETURN E31 -> ISSUE E32`, whereas `P3` sees `RETURN E31 -> ISSUE E32 -> ISSUE E31`). Applying stateful custody rules in local arrival order causes `P3` to reject `RETURN E31` (asset not yet issued), diverging from `P0/P1`. Consensus ordering is therefore mandatory.

---

## Q5. The Bounded Mining Contest (10 Marks)

### Execution
```bash
cd Q5_Proof_of_Work_Bounded_Search
python3 q5_solution.py
```

### Findings
- **Part (a) Bounded Search (`budget = 2,048` per round, `difficulty = 3`):**
  - **Miner A (`ISSUE E41`):** Exhausted Rounds 1–5 (`0..10239`), succeeded in **Round 6** at **nonce `10324`** (`10,325` attempts), digest `000b41b3ec8d329a85074f1b880486590c63bcd383e80e3226c6696a29919013`.
  - **Miner B (`ISSUE E42`):** Exhausted Rounds 1–4 (`0..8191`), succeeded in **Round 5** at **nonce `8326`** (`8,327` attempts), digest `0008ed6783de056cb85d3e1fc5beb48d2c52159db861efe69a5df95fd4491bb1`.
- **Part (b) Independent Verification & Tamper Tests:**
  - Both original records pass full verification.
  - **Test 1 (`previous_hash="parent-B"`, old nonce & digest):** Claimed digest still starts with `"000"`, **but fails full verification** because recomputed digest (`120289ee...`) neither matches the claimed digest nor meets the `"000"` target.
  - **Test 2 (original header & nonce, digest replaced by `'0'*64`):** Claimed digest starts with `"000"`, **but fails full verification** because `recomputed_digest != claimed_digest`.
- **Part (c) Difficulty 4 Comparison & Nonce Magnitude Assessment:**
  - At **difficulty 4**, Miner A required **14 rounds**, winning at **nonce `28322`** (`28,323` attempts — `2.74x` more attempts than difficulty 3), digest `00001301ee9a4a94ca2302ae656fff0bf964515aa138dc725e35fbbd89f1f399`.
  - **Assessment:** A smaller winning nonce on a different header (e.g., Miner B's `8326` vs. Miner A's `10324`) **is not** evidence of stronger Proof-of-Work. Because SHA-256 outputs are uniform and unpredictable, finding an earlier valid nonce on a different block header is purely probabilistic luck; Proof-of-Work strength is measured by the **difficulty target** (expected work $16^d$), not the winning nonce value.
