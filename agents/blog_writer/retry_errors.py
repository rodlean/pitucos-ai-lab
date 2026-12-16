import csv
import sys
from datetime import datetime, timedelta
from pathlib import Path


def parse_slot(raw: str):
    raw = (raw or "").strip()
    if not raw:
        return None
    for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M"):
        try:
            return datetime.strptime(raw, fmt)
        except ValueError:
            continue
    return None

def is_failed_row(r: dict) -> bool:
    status = (r.get("status") or "").strip().lower()
    err = (r.get("error") or r.get("message") or "")
    return status == "error" or "503" in err or "UNAVAILABLE" in err

def plan_groups(orig_csv: Path, results_csv: Path, interval_h: float, offset_days: int):
    out_dir = orig_csv.parent
    now = datetime.now()
    with orig_csv.open(encoding="utf-8-sig", newline="") as f:
        orig_rows = list(csv.DictReader(f))
        orig_fields = list(orig_rows[0].keys()) if orig_rows else []
    with results_csv.open(encoding="utf-8-sig", newline="") as f:
        res_rows = list(csv.DictReader(f))

    failed_items = []
    for r in [x for x in res_rows if is_failed_row(x)]:
        r_line = str(r.get("csv_line") or r.get("row") or r.get("linha") or "").strip()
        r_topic = (r.get("topic") or r.get("pauta") or "").strip()
        orig_match = next(
            (o for i, o in enumerate(orig_rows)
             if str(i + 2) == r_line or (r_topic and (o.get("topic") or o.get("pauta") or "").strip() == r_topic)),
            None,
        )
        dt = parse_slot(r.get("scheduled_for", ""))
        if dt is None:
            idx_fb = max((int(r_line) - 2) if r_line.isdigit() else 0, 0)
            dt = now + timedelta(days=offset_days) + timedelta(hours=interval_h * idx_fb)
        base = dict(orig_match) if orig_match else {}
        if not base.get("topic") and r_topic:
            base["topic"] = r_topic
        failed_items.append({"csv_line": r_line, "topic": r_topic or base.get("topic", ""), "dt": dt, "orig_data": base})

    failed_items.sort(key=lambda x: x["dt"])
    raw_groups = []
    for item in failed_items:
        exp_next = (raw_groups[-1][-1]["dt"] + timedelta(hours=interval_h)) if raw_groups else None
        if raw_groups and item["dt"] == exp_next:
            raw_groups[-1].append(item)
        else:
            raw_groups.append([item])

    next_allowed = None
    for grp in raw_groups:
        if grp[0]["dt"] < now:
            shifted = grp[0]["dt"] + timedelta(days=offset_days)
            while shifted < now:
                shifted += timedelta(days=offset_days)
            delta = shifted - grp[0]["dt"]
            for it in grp:
                it["dt"] = it["dt"] + delta
        if next_allowed and grp[0]["dt"] < next_allowed:
            delta = next_allowed - grp[0]["dt"]
            for it in grp:
                it["dt"] = it["dt"] + delta
        next_allowed = grp[-1]["dt"] + timedelta(hours=interval_h)

    for idx, grp in enumerate(raw_groups, start=1):
        p = out_dir / f"pautas_retry_grupo_{idx}.csv"
        out_res = out_dir / f"batch_results_retry_{idx}.csv"
        fields = orig_fields if orig_fields else list(grp[0]["orig_data"].keys())
        with p.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows([{k: it["orig_data"].get(k, "") for k in fields} for it in grp])
        print(f"GROUP|{idx}|{p}|{out_res}|{grp[0]['dt'].strftime('%Y-%m-%d %H:%M')}|{int(interval_h)}")

def sync_results(results_path: Path, retry_res_path: Path):
    if not retry_res_path.exists():
        return
    with results_path.open(encoding="utf-8-sig", newline="") as f:
        main_rows = list(csv.DictReader(f))
        main_fields = list(main_rows[0].keys()) if main_rows else []
    with retry_res_path.open(encoding="utf-8-sig", newline="") as f:
        retry_rows = list(csv.DictReader(f))

    by_line = {str(r.get("csv_line") or r.get("row") or r.get("linha") or "").strip(): r for r in retry_rows if str(r.get("csv_line") or r.get("row") or r.get("linha") or "").strip()}
    by_topic = {(r.get("topic") or r.get("pauta") or "").strip(): r for r in retry_rows if (r.get("topic") or r.get("pauta") or "").strip()}

    updated, removed, pending = [], 0, 0
    for r in main_rows:
        if not is_failed_row(r):
            updated.append(r)
            continue
        ln = str(r.get("csv_line") or r.get("row") or r.get("linha") or "").strip()
        tp = (r.get("topic") or r.get("pauta") or "").strip()
        m = by_line.get(ln) or by_topic.get(tp)
        if m is None:
            updated.append(r)
            pending += 1
        elif is_failed_row(m):
            merged = dict(r)
            for k, v in m.items():
                if k in merged and v:
                    merged[k] = v
            updated.append(merged)
            pending += 1
        else:
            removed += 1

    with results_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=main_fields)
        w.writeheader()
        w.writerows(updated)
    print(f"Sincronizado {results_path}: {removed} removida(s) por sucesso | {pending} pendente(s) com erro.")

if __name__ == "__main__":
    if sys.argv[1] == "plan":
        plan_groups(Path(sys.argv[2]), Path(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5]))
    elif sys.argv[1] == "sync":
        sync_results(Path(sys.argv[2]), Path(sys.argv[3]))
