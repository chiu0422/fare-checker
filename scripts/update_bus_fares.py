#!/usr/bin/env python3
"""Download and compress official Transport Department HK bus route & fare data.

Sources (DATA.GOV.HK / Transport Department):
  - https://static.data.gov.hk/td/routes-fares-xml/ROUTE_BUS.xml
  - https://static.data.gov.hk/td/routes-fares-xml/RSTOP_BUS.xml
  - https://static.data.gov.hk/td/routes-fares-xml/FARE_BUS.xml

Produces:
  - data/bus_fares.json  (compact, 100% lossless KMB / CTB / KMB+CTB / LWB / LWB+CTB fares)
  - data/bus_meta.json   (update timestamp, counts, and SHA-256 hash)
"""

import datetime
import hashlib
import json
import os
import re
import tempfile
import urllib.request
import xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo

BASE_URL = "https://static.data.gov.hk/td/routes-fares-xml/"
ALLOWED_COMPANIES = {"KMB", "CTB", "KMB+CTB", "LWB", "LWB+CTB"}
BR_RE = re.compile(r"\s*/?\s*<br\s*/?>\s*", re.IGNORECASE)
ROUTE_SORT_RE = re.compile(r"^([A-Z]*)(\d+)(.*)$")


def clean_stop_name(s: str) -> str:
    if not s or not s.strip():
        return ""
    parts = [p.strip() for p in BR_RE.split(s) if p.strip()]
    uniq = []
    for p in parts:
        if p not in uniq:
            uniq.append(p)
    return " / ".join(uniq)


def download_file(url: str, dest: str) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=180) as resp, open(dest, "wb") as out:
        while True:
            chunk = resp.read(1024 * 256)
            if not chunk:
                break
            out.write(chunk)


def round_price(p: float) -> float:
    return round(float(p), 2)


def parse_routes(path: str):
    routes_by_id = {}
    generated_at = ""
    for event, elem in ET.iterparse(path, events=("start", "end")):
        if event == "start" and elem.tag == "dataroot":
            generated_at = elem.attrib.get("generated", "")
        elif event == "end" and elem.tag == "ROUTE":
            co = (elem.findtext("COMPANY_CODE") or "").strip()
            rid = (elem.findtext("ROUTE_ID") or "").strip()
            if rid and co in ALLOWED_COMPANIES:
                try:
                    st = int((elem.findtext("SPECIAL_TYPE") or "0").strip())
                except ValueError:
                    st = 0
                try:
                    ff = round_price(float((elem.findtext("FULL_FARE") or "0").strip()))
                except ValueError:
                    ff = 0.0
                routes_by_id[rid] = {
                    "id": rid,
                    "c": co,
                    "r": (elem.findtext("ROUTE_NAMEE") or "").strip(),
                    "sm": (elem.findtext("SERVICE_MODE") or "").strip(),
                    "st": st,
                    "oc": (elem.findtext("LOC_START_NAMEC") or "").strip(),
                    "oe": (elem.findtext("LOC_START_NAMEE") or "").strip(),
                    "dc": (elem.findtext("LOC_END_NAMEC") or "").strip(),
                    "de": (elem.findtext("LOC_END_NAMEE") or "").strip(),
                    "ff": ff,
                }
            elem.clear()
    return routes_by_id, generated_at


def parse_stops(path: str, routes_by_id: dict):
    stop_dict = {}
    stop_list = []
    rstop_map = {}
    for _, elem in ET.iterparse(path, events=("end",)):
        if elem.tag == "RSTOP":
            rid = (elem.findtext("ROUTE_ID") or "").strip()
            if rid in routes_by_id:
                rseq = int((elem.findtext("ROUTE_SEQ") or "0").strip())
                sseq = int((elem.findtext("STOP_SEQ") or "0").strip())
                pd = int((elem.findtext("STOP_PICK_DROP") or "3").strip())
                nc = clean_stop_name(elem.findtext("STOP_NAMEC") or "")
                ne = clean_stop_name(elem.findtext("STOP_NAMEE") or "")
                skey = f"{nc}\t{ne}"
                idx = stop_dict.get(skey)
                if idx is None:
                    idx = len(stop_list)
                    stop_dict[skey] = idx
                    stop_list.append([nc, ne])
                rstop_map.setdefault((rid, rseq), []).append((sseq, idx, pd))
            elem.clear()
    return stop_list, rstop_map


def parse_fares(path: str, routes_by_id: dict):
    fare_map = {}
    fare_rows = 0
    for _, elem in ET.iterparse(path, events=("end",)):
        if elem.tag == "FARE":
            rid = (elem.findtext("ROUTE_ID") or "").strip()
            if rid in routes_by_id:
                rseq = int((elem.findtext("ROUTE_SEQ") or "0").strip())
                on_seq = int((elem.findtext("ON_SEQ") or "0").strip())
                off_seq = int((elem.findtext("OFF_SEQ") or "0").strip())
                price = round_price(float((elem.findtext("PRICE") or "0").strip()))
                by_on = fare_map.setdefault((rid, rseq), {})
                by_off = by_on.setdefault(on_seq, {})
                by_off[off_seq] = price
                fare_rows += 1
            elem.clear()
    return fare_map, fare_rows


def route_sort_key(grp: dict):
    r = grp["r"]
    co = grp["c"]
    m = ROUTE_SORT_RE.match(r)
    if m:
        return (m.group(1), int(m.group(2)), m.group(3), co)
    return ("ZZZ", 99999, r, co)


def build(td_dir: str, out_dir: str) -> bool:
    routes_by_id, generated_at = parse_routes(os.path.join(td_dir, "ROUTE_BUS.xml"))
    if len(routes_by_id) < 500:
        raise SystemExit(f"Unexpectedly few bus routes: {len(routes_by_id)}")

    stop_list, rstop_map = parse_stops(os.path.join(td_dir, "RSTOP_BUS.xml"), routes_by_id)
    if len(stop_list) < 1000:
        raise SystemExit(f"Unexpectedly few bus stops: {len(stop_list)}")

    fare_map, fare_rows = parse_fares(os.path.join(td_dir, "FARE_BUS.xml"), routes_by_id)
    if fare_rows < 100000:
        raise SystemExit(f"Unexpectedly few bus fare rows: {fare_rows}")

    groups = {}
    one_way_count = 0
    two_way_count = 0
    mismatches = 0

    for (rid, rseq), stops_raw in rstop_map.items():
        stops_raw.sort(key=lambda x: x[0])
        if len(stops_raw) < 2:
            continue
        by_on = fare_map.get((rid, rseq))
        if not by_on:
            continue

        rt = routes_by_id[rid]
        on_keys = sorted(by_on.keys())
        is_two_way = any(len(set(by_on[on].values())) > 1 for on in on_keys)

        compact_stops = [
            [sseq, idx] if pd == 3 else [sseq, idx, pd]
            for sseq, idx, pd in stops_raw
        ]

        dir_entry = {
            "id": rid,
            "seq": rseq,
            "sp": 1 if (rt["st"] != 0 or rt["sm"] != "R") else 0,
            "oc": rt["oc"] if rseq == 1 else rt["dc"],
            "dc": rt["dc"] if rseq == 1 else rt["oc"],
            "oe": rt["oe"] if rseq == 1 else rt["de"],
            "de": rt["de"] if rseq == 1 else rt["oe"],
            "ff": rt["ff"],
            "s": compact_stops,
        }

        if not is_two_way:
            one_way_count += 1
            segs = []
            last_p = None
            for on in on_keys:
                p = next(iter(by_on[on].values()))
                if last_p is None or p != last_p:
                    segs.append([on, p])
                    last_p = p
            dir_entry["f"] = segs

            # Verify 100% lossless round-trip
            for on in on_keys:
                got = None
                for s_on, p in segs:
                    if s_on <= on:
                        got = p
                    else:
                        break
                for _, expected in by_on[on].items():
                    if got != expected:
                        mismatches += 1
        else:
            two_way_count += 1
            rows = []
            last_row_key = None
            for on in on_keys:
                by_off = by_on[on]
                csegs = []
                last_p = None
                for off in sorted(by_off.keys()):
                    p = by_off[off]
                    if last_p is None:
                        csegs.append([0, p])
                        last_p = p
                    elif p != last_p:
                        csegs.append([off, p])
                        last_p = p
                row_key = tuple(tuple(x) for x in csegs)
                if row_key != last_row_key:
                    rows.append([on, csegs])
                    last_row_key = row_key
            dir_entry["f2"] = rows

            # Verify 100% lossless round-trip
            for on in on_keys:
                row = None
                for r_on, csegs in rows:
                    if r_on <= on:
                        row = csegs
                    else:
                        break
                for off, expected in by_on[on].items():
                    got = None
                    for c_off, p in row:
                        if c_off <= off:
                            got = p
                        else:
                            break
                    if got != expected:
                        mismatches += 1

        gkey = (rt["r"], rt["c"])
        grp = groups.get(gkey)
        if grp is None:
            grp = {"r": rt["r"], "c": rt["c"], "d": []}
            groups[gkey] = grp
        grp["d"].append(dir_entry)

    if mismatches != 0:
        raise SystemExit(f"Lossless verification failed with {mismatches} mismatches")

    for grp in groups.values():
        grp["d"].sort(key=lambda d: (d["sp"], d["seq"], int(d["id"])))

    sorted_routes = sorted(groups.values(), key=route_sort_key)

    core_json = json.dumps(
        {"stops": stop_list, "routes": sorted_routes},
        ensure_ascii=False,
        separators=(",", ":"),
    )
    data_sha256 = hashlib.sha256(core_json.encode("utf-8")).hexdigest()

    meta_path = os.path.join(out_dir, "bus_meta.json")
    data_path = os.path.join(out_dir, "bus_fares.json")

    old_sha = None
    if os.path.exists(meta_path):
        try:
            with open(meta_path, "r", encoding="utf-8") as f:
                old_sha = json.load(f).get("data_sha256")
        except Exception:
            old_sha = None

    changed = (data_sha256 != old_sha) or (not os.path.exists(data_path))
    if not changed:
        print("No bus fare changes detected.")
        return False

    updated_hkt = (
        generated_at.replace("T", " ") + " HKT"
        if generated_at
        else datetime.datetime.now(ZoneInfo("Asia/Hong_Kong")).strftime("%Y-%m-%d %H:%M:%S HKT")
    )

    payload = {
        "v": 1,
        "source": BASE_URL,
        "updated_at": updated_hkt,
        "stops": stop_list,
        "routes": sorted_routes,
    }
    os.makedirs(out_dir, exist_ok=True)
    with open(data_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))

    meta = {
        "source": BASE_URL,
        "updated_at": updated_hkt,
        "route_groups": len(sorted_routes),
        "directions": one_way_count + two_way_count,
        "stops": len(stop_list),
        "fare_pairs": fare_rows,
        "data_sha256": data_sha256,
    }
    with open(meta_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
        f.write("\n")

    print(
        f"Updated bus fares: {len(sorted_routes)} route groups, "
        f"{one_way_count + two_way_count} directions ({two_way_count} two-way), "
        f"{fare_rows} fare pairs, sha256={data_sha256[:12]}."
    )
    return True


def main() -> None:
    out_dir = os.path.join(os.getcwd(), "data")
    with tempfile.TemporaryDirectory() as td_dir:
        for fname in ("ROUTE_BUS.xml", "RSTOP_BUS.xml", "FARE_BUS.xml"):
            print(f"Downloading {fname}...")
            download_file(BASE_URL + fname, os.path.join(td_dir, fname))
        changed = build(td_dir, out_dir)

    gh_out = os.environ.get("GITHUB_OUTPUT")
    if gh_out:
        with open(gh_out, "a", encoding="utf-8") as f:
            f.write(f"bus_changed={'true' if changed else 'false'}\n")


if __name__ == "__main__":
    main()
