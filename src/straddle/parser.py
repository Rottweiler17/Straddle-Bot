"""Parse the multi-section MT5 history workbook into canonical tables.

Section headings are detected, never assumed by row number. Each record keeps its
worksheet row, its original timestamp text and its original identifiers.
"""
import warnings

import openpyxl
import pandas as pd

HEADINGS = ("Positions", "Orders", "Deals", "Open Positions", "Working Orders", "Results")
REQUIRED = ("Positions", "Orders", "Deals", "Results")
COLUMNS = {
    "Positions": ["open_time", "position", "symbol", "type", "volume", "open_price", "sl", "tp",
                  "close_time", "close_price", "commission", "swap", "profit"],
    "Orders": ["open_time", "order", "symbol", "type", "volume", "price", "sl", "tp",
               "done_time", "state", None, "comment"],
    "Deals": ["time", "deal", "symbol", "type", "direction", "volume", "price", "order",
              "commission", "fee", "swap", "profit", "balance", "comment"],
    "Open Positions": ["open_time", "position", "symbol", "type", "volume", "open_price", "sl", "tp",
                       "market_price", "swap", None, "profit", "comment"],
    "Working Orders": ["open_time", "order", "symbol", "type", "volume", "price", "sl", "tp",
                       "market_price", "state", None, "comment"],
}
FIRST_HEADER = {"Positions": ("Time", "Position"), "Orders": ("Open Time", "Order"),
                "Deals": ("Time", "Deal"), "Open Positions": ("Time", "Position"),
                "Working Orders": ("Open Time", "Order")}
NUMERIC = ("open_price", "close_price", "price", "commission", "fee", "swap", "profit",
           "balance", "market_price")
TIME_FORMAT = "%Y.%m.%d %H:%M:%S"


def read_rows(path):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        rows = [tuple(r) for r in wb[wb.sheetnames[0]].iter_rows(values_only=True)]
        wb.close()
    width = max(15, max(map(len, rows)))
    return [r + (None,) * (width - len(r)) for r in rows]


def find_sections(rows):
    found = {}
    for i, r in enumerate(rows):
        if r[0] in HEADINGS and all(c is None for c in r[1:]):
            if r[0] in found:
                raise ValueError(f"section {r[0]!r} appears twice (rows {found[r[0]] + 1}, {i + 1})")
            found[r[0]] = i
    missing = [h for h in REQUIRED if h not in found]
    if missing:
        raise ValueError(f"missing report sections: {missing}")
    return found


def _table(rows, name, start, end):
    header = rows[start + 1]
    if tuple(header[:2]) != FIRST_HEADER[name]:
        raise ValueError(f"unexpected {name} header at row {start + 2}: {header[:4]}")
    cols = COLUMNS[name]
    recs = []
    for i in range(start + 2, end):
        r = rows[i]
        if not isinstance(r[0], str) or not r[0][:4].isdigit():   # totals / summary rows
            continue
        rec = {"source_section": name, "source_row": i + 1}
        rec.update({c: r[k] for k, c in enumerate(cols) if c})
        recs.append(rec)
    df = pd.DataFrame(recs, columns=["source_section", "source_row"] + [c for c in cols if c])
    for c in [c for c in df.columns if c.endswith("time") or c == "time"]:
        df[c + "_raw"] = df[c]
        df[c] = pd.to_datetime(df[c], format=TIME_FORMAT)          # raises on malformed text
    for c in ("position", "order", "deal"):
        if c in df:
            df[c] = pd.to_numeric(df[c]).astype("Int64")
    if name in ("Orders", "Working Orders"):
        split = df["volume"].astype(str).str.split(" / ", expand=True).reindex(columns=[0, 1])
        df["volume_raw"] = df["volume"]
        df["volume"] = pd.to_numeric(split[0])
        df["volume_filled"] = pd.to_numeric(split[1])
    else:
        df["volume"] = pd.to_numeric(df["volume"])
    for c in NUMERIC:
        if c in df:
            if c == "price" and name == "Orders":
                df["price_raw"] = df[c]
                df[c] = pd.to_numeric(df[c], errors="coerce")      # "market" is a legal value
            else:
                df[c] = pd.to_numeric(df[c])
    return df


def _metrics(rows, start):
    out = {}
    for r in rows[start + 1:]:
        cells = [c for c in r if c is not None]
        for k, v in zip(cells, cells[1:]):
            if isinstance(k, str) and k.endswith(":") and not (isinstance(v, str) and v.endswith(":")):
                out[k[:-1]] = v
    return pd.DataFrame(sorted(out.items()), columns=["metric", "reported"])


def parse(path):
    rows = read_rows(path)
    sec = find_sections(rows)
    order = sorted(sec, key=sec.get)
    end = {n: (sec[order[i + 1]] if i + 1 < len(order) else len(rows)) for i, n in enumerate(order)}
    t = {n.lower().replace(" ", "_"): _table(rows, n, sec[n], end[n]) for n in order if n != "Results"}
    t["report_metrics"] = _metrics(rows, sec["Results"])
    d = t["deals"]
    t["account_balance_events"] = d[d.type == "balance"].reset_index(drop=True)
    return t
