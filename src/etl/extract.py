"""
Extract layer.

Loads the six required tables from either .xlsx or .csv, from a directory
(bulk load, e.g. the sample dataset or a folder of real Olist exports) or
from a dict of in-memory file-like objects (the upload path used by the API).

Deliberately tolerant of file naming: matches on substrings from
config.EXPECTED_FILES rather than requiring exact filenames, since a store
owner or reviewer uploading files by hand will rarely match names exactly.
"""
from pathlib import Path
from typing import Dict, Optional, Union

import pandas as pd

from src.utils.config import EXPECTED_FILES

FileLike = Union[str, Path, "IO"]


class MissingTableError(Exception):
    """Raised when a required table can't be matched from the given inputs."""


def _read_any(source: FileLike) -> pd.DataFrame:
    """Read a single table from a path or file-like object, xlsx or csv."""
    name = getattr(source, "name", str(source)).lower()
    if name.endswith(".csv"):
        return pd.read_csv(source)
    if name.endswith((".xlsx", ".xls")):
        return pd.read_excel(source)
    # fall back: try excel first (most common for this dataset), then csv
    try:
        return pd.read_excel(source)
    except Exception:
        if hasattr(source, "seek"):
            source.seek(0)
        return pd.read_csv(source)


def _match_key(filename: str) -> Optional[str]:
    lowered = filename.lower()
    for key, aliases in EXPECTED_FILES.items():
        if any(alias in lowered for alias in aliases):
            return key
    return None


def load_from_directory(directory: Union[str, Path]) -> Dict[str, pd.DataFrame]:
    """Load all required tables from a directory of xlsx/csv files."""
    directory = Path(directory)
    tables: Dict[str, pd.DataFrame] = {}
    for path in sorted(directory.glob("*")):
        if path.suffix.lower() not in (".xlsx", ".xls", ".csv"):
            continue
        key = _match_key(path.stem)
        if key:
            tables[key] = _read_any(path)
    _validate(tables)
    return tables


def load_from_uploads(files: Dict[str, FileLike]) -> Dict[str, pd.DataFrame]:
    """
    Load tables from an upload dict as produced by the FastAPI endpoint:
    { "orders.xlsx": <UploadFile>, "order_items.xlsx": <UploadFile>, ... }
    Keys may be arbitrary filenames; we match by content the same way as
    load_from_directory does, using the provided filename.
    """
    tables: Dict[str, pd.DataFrame] = {}
    for filename, filelike in files.items():
        key = _match_key(filename)
        if key:
            tables[key] = _read_any(filelike)
    _validate(tables)
    return tables


def _validate(tables: Dict[str, pd.DataFrame]) -> None:
    required = {"orders", "order_items", "order_payments", "products", "customers"}
    missing = required - tables.keys()
    if missing:
        raise MissingTableError(
            f"Missing required table(s): {sorted(missing)}. "
            f"Expected files matching: "
            f"{ {k: v for k, v in EXPECTED_FILES.items() if k in missing} }"
        )
