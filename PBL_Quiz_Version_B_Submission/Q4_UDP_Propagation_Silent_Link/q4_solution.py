#!/usr/bin/env python3
"""Q4: The peer network with a silent link."""
import hashlib
import json
import socket
import threading
import time
import csv

def sha256_hex(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()

def run_scenario(omit_m2: bool = False, inject_m1_at_p2_after_m8: bool = False):
    node_count = 4
    sockets = []
    for _ in range(node_count):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.bind(("127.0.0.1", 0))
        s.settimeout(0.05)
        sockets.append(s)

    addresses = [s.getsockname() for s in sockets]
    seen = [set() for _ in range(node_count)]
    history = [[] for _ in range(node_count)]
    decision_log = []
    link_p1_p2_active = threading.Event()  # Initially cleared (silent link)
    stop_event = threading.Event()
    lock = threading.Lock()

    def log_decision(msg: str):
        with lock:
            decision_log.append(msg)

    def listener(i: int):
        while not stop_event.is_set():
            try:
                data, src = sockets[i].recvfrom(4096)
            except socket.timeout:
                continue
            except OSError:
                break

            try:
                pkt = json.loads(data.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                log_decision(f"P{i}: REJECT malformed JSON")
                continue

            if not isinstance(pkt, dict) or "payload" not in pkt or "id" not in pkt:
                log_decision(f"P{i}: REJECT missing required fields (payload/id) -> {pkt}")
                continue

            payload = pkt["payload"]
            msg_id = pkt["id"]
            if not isinstance(payload, str) or not isinstance(msg_id, str):
                log_decision(f"P{i}: REJECT invalid field types")
                continue

            if sha256_hex(payload) != msg_id:
                log_decision(f"P{i}: REJECT digest mismatch for payload='{payload}' (id={msg_id[:12]}...)")
                continue

            if msg_id in seen[i]:
                log_decision(f"P{i}: DUPLICATE ignored payload='{payload}' (id={msg_id[:12]}...)")
                continue

            seen[i].add(msg_id)
            history[i].append(payload)
            target = (i + 1) % node_count

            if i == 1 and target == 2 and not link_p1_p2_active.is_set():
                log_decision(f"P{i}: ACCEPT payload='{payload}' | DROP forward to P2 (link P1->P2 silent)")
            else:
                sockets[i].sendto(data, addresses[target])
                log_decision(f"P{i}: ACCEPT payload='{payload}' | FORWARD to P{target}")

    threads = []
    for i in range(node_count):
        t = threading.Thread(target=listener, args=(i,), daemon=True)
        t.start()
        threads.append(t)

    sender_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    def inject(label: str, target_peer: int, packet_dict: dict):
        log_decision(f"--- {label} -> P{target_peer}: {packet_dict} ---")
        sender_sock.sendto(json.dumps(packet_dict).encode("utf-8"), addresses[target_peer])
        time.sleep(0.18)

    id_e31 = sha256_hex("ISSUE E31")
    id_ret_e31 = sha256_hex("RETURN E31")
    id_e32 = sha256_hex("ISSUE E32")

    # M1 -> P0: ISSUE E31; matching ID
    inject("M1", 0, {"payload": "ISSUE E31", "id": id_e31})

    # M2 -> P2: ISSUE E31; same ID as M1
    if not omit_m2:
        inject("M2", 2, {"payload": "ISSUE E31", "id": id_e31})

    # M3 -> P3: RETURN E31; matching ID
    inject("M3", 3, {"payload": "RETURN E31", "id": id_ret_e31})

    # M4: Restore P1 -> P2 forwarding
    link_p1_p2_active.set()
    log_decision("--- M4: RESTORED P1 -> P2 forwarding link ---")
    time.sleep(0.05)

    # M5 -> P1: Exact copy of M1
    inject("M5", 1, {"payload": "ISSUE E31", "id": id_e31})

    # M6 -> P0: ISSUE E32; ID copied from M3
    inject("M6", 0, {"payload": "ISSUE E32", "id": id_ret_e31})

    # M7 -> P1: ISSUE E32; matching ID
    inject("M7", 1, {"payload": "ISSUE E32", "id": id_e32})

    # M8 -> P2: JSON with payload but no ID
    inject("M8", 2, {"payload": "ISSUE E33"})

    history_after_m8 = [list(h) for h in history]

    if inject_m1_at_p2_after_m8:
        inject("M9 (Post-M8 M1 at P2)", 2, {"payload": "ISSUE E31", "id": id_e31})

    stop_event.set()
    sender_sock.close()
    for s in sockets:
        s.close()
    for t in threads:
        t.join(timeout=1.0)

    return decision_log, history_after_m8, history

if __name__ == "__main__":
    print("=== PART (a): FULL SCENARIO (M1..M8) ===")
    logs_a, _, hist_a = run_scenario(omit_m2=False, inject_m1_at_p2_after_m8=False)
    for line in logs_a:
        print(line)
    print("\nOrdered Receipt History (Part a):")
    for idx, h in enumerate(hist_a):
        print(f"  P{idx}: {h}")

    print("\n=== PART (b): CLEAN RUN WITH M2 OMITTED + POST-M8 M1 INJECTION AT P2 ===")
    logs_b, hist_b_before, hist_b_after = run_scenario(omit_m2=True, inject_m1_at_p2_after_m8=True)
    for line in logs_b:
        print(line)
    print("\nReceipt History Immediately AFTER M8 (Before final M1 injection at P2):")
    for idx, h in enumerate(hist_b_before):
        print(f"  P{idx}: {h}")
    print("\nReceipt History AFTER Final M1 Injection at P2:")
    for idx, h in enumerate(hist_b_after):
        print(f"  P{idx}: {h}")

    with open("peer_histories.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Scenario", "Peer", "Ordered_Receipt_History", "Accepted_ID_Set"])
        for idx in range(4):
            w.writerow(["Part_a_M1_to_M8", f"P{idx}", " -> ".join(hist_a[idx]), str(sorted(set(hist_a[idx])))])
        for idx in range(4):
            w.writerow(["Part_b_Before_Final_M1", f"P{idx}", " -> ".join(hist_b_before[idx]), str(sorted(set(hist_b_before[idx])))])
        for idx in range(4):
            w.writerow(["Part_b_After_Final_M1", f"P{idx}", " -> ".join(hist_b_after[idx]), str(sorted(set(hist_b_after[idx])))])
