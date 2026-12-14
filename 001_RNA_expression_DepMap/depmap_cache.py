"""Validate data before replacing a local DepMap file."""
import csv
from pathlib import Path
from tempfile import NamedTemporaryFile

import pandas as pd


def checked_table(path, required):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream, strict=True)
        width = len(next(rows, []))
        if width < 2 or any(len(row) != width for row in rows):
            raise ValueError("Incomplete CSV rows")
    frame = pd.read_csv(path)
    if frame.empty or not required.issubset(frame.columns):
        raise ValueError("Missing rows or required DepMap columns")
    return frame


def load_csv(filename, required, fetch):
    path = Path(filename)
    if path.is_file():
        try:
            return checked_table(path, required)
        except (ValueError, csv.Error):
            pass
    with NamedTemporaryFile(dir=path.parent, delete=False) as output:
        temp = Path(output.name)
    try:
        with fetch() as response, temp.open("wb") as stream:
            response.raise_for_status()
            for block in response.iter_content(1024 * 1024):
                stream.write(block)
        try:
            frame = checked_table(temp, required)
        except csv.Error as error:
            raise ValueError("Malformed CSV") from error
        temp.replace(path)
        return frame
    finally:
        temp.unlink(missing_ok=True)


def invalidate_preview(state):
    if state.get("preview_cells") == tuple(state["keep_cells_final"]):
        return
    for key in ("preview_cells", "excel_data", "gene_list", "extracted_RNA_data",
                "selected_gene", "sorted_df"):
        state.pop(key, None)
    state["df_to_plot"] = pd.DataFrame()
    state["displayed_df_to_plot"] = pd.DataFrame()
