"""Turns CSV text into dataset rows keyed by one column."""
import csv
import io


def parse_csv(text: str, key_column: str, max_rows: int = 50_000) -> tuple[list[str], dict[str, dict]]:
    reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff")))
    columns = [c.strip() for c in (reader.fieldnames or [])]
    if key_column not in columns:
        raise ValueError(f"key column '{key_column}' is not in the CSV header")
    rows: dict[str, dict] = {}
    for i, raw in enumerate(reader):
        if i >= max_rows:
            raise ValueError(f"more than {max_rows} rows; split the file or store it in R2")
        row = {k.strip(): _value(v) for k, v in raw.items() if k is not None}
        key = str(row.get(key_column) or "").strip()
        if key:
            rows[key] = row
    return columns, rows


def _value(v: str | None):
    """Keep numbers as numbers so the site and apps can sort and chart them."""
    if v is None:
        return None
    s = v.strip()
    if s == "":
        return None
    try:
        return int(s) if s.lstrip("-").isdigit() else float(s)
    except ValueError:
        return s
