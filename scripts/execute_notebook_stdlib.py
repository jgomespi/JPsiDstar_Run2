#!/usr/bin/env python3
"""Execute plain-Python notebook cells without requiring nbformat/nbclient.

This project notebook intentionally contains no magics. The runner executes code
cells in a shared namespace, captures textual output, and atomically saves a
notebook checkpoint after each completed cell and on failure.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import sys
import time
import traceback
from pathlib import Path

from durable_io import atomic_json


class CapturedLogStream(io.StringIO):
    """Keep original notebook text and mirror each write to the live log."""

    def __init__(self, log):
        super().__init__()
        self._log = log

    def write(self, text: str) -> int:
        count = super().write(text)
        # Progress bars use carriage returns. Separate updates in the log so
        # tail does not return one enormous line; keep notebook text unchanged.
        self._log.write(text.replace("\r", "\n"))
        self._log.flush()
        return count


def compact_display(value=None, **_: object) -> None:
    if value is None:
        return
    if hasattr(value, "to_string"):
        try:
            print(value.to_string())
            return
        except Exception:
            pass
    print(repr(value))


def stream_output(name: str, text: str) -> dict:
    return {"name": name, "output_type": "stream", "text": text.splitlines(keepends=True)}


def save_notebook(notebook: dict, path: Path) -> None:
    atomic_json(path, notebook, indent=1)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    with args.input.open(encoding="utf-8") as handle:
        notebook = json.load(handle)

    namespace = {
        "__name__": "__main__",
        "__file__": str(args.input.resolve()),
        "display": compact_display,
    }
    started = time.time()
    execution_count = 0
    notebook.setdefault("metadata", {})["stdlib_execution"] = {
        "runner": Path(__file__).name,
        "started_unix": started,
        "python": sys.version,
        "cwd": os.getcwd(),
        "completed": False,
        "last_completed_cell": None,
        "code_cells_executed": 0,
    }
    # An executed input notebook must not lend stale output to a new checkpoint.
    for cell in notebook.get("cells", []):
        if cell.get("cell_type") == "code":
            cell["execution_count"] = None
            cell["outputs"] = []
    save_notebook(notebook, args.output)

    for index, cell in enumerate(notebook.get("cells", [])):
        if cell.get("cell_type") != "code":
            continue
        code = "".join(cell.get("source", []))
        execution_count += 1
        cell["execution_count"] = execution_count
        cell["outputs"] = []
        print(f"[runner] cell {index} start", flush=True)
        stdout = CapturedLogStream(sys.stdout)
        stderr = CapturedLogStream(sys.stderr)
        try:
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                exec(compile(code, f"{args.input.name}:cell-{index}", "exec"), namespace)
        except BaseException as exc:
            out_text = stdout.getvalue()
            err_text = stderr.getvalue()
            if out_text:
                cell["outputs"].append(stream_output("stdout", out_text))
            if err_text:
                cell["outputs"].append(stream_output("stderr", err_text))
            tb = traceback.format_exc()
            cell["outputs"].append({
                "ename": type(exc).__name__,
                "evalue": str(exc),
                "output_type": "error",
                "traceback": tb.splitlines(),
            })
            notebook["metadata"]["stdlib_execution"].update({
                "completed": False,
                "failed_cell": index,
                "elapsed_seconds": time.time() - started,
            })
            save_notebook(notebook, args.output)
            print(f"[runner] cell {index} FAILED; partial notebook: {args.output}", flush=True)
            print(tb, file=sys.stderr, flush=True)
            return 1

        out_text = stdout.getvalue()
        err_text = stderr.getvalue()
        if out_text:
            cell["outputs"].append(stream_output("stdout", out_text))
        if err_text:
            cell["outputs"].append(stream_output("stderr", err_text))
        print(f"[runner] cell {index} done ({len(out_text)} stdout chars)", flush=True)
        notebook["metadata"]["stdlib_execution"].update({
            "last_completed_cell": index,
            "code_cells_executed": execution_count,
            "elapsed_seconds": time.time() - started,
        })
        save_notebook(notebook, args.output)

    notebook["metadata"]["stdlib_execution"].update({
        "completed": True,
        "elapsed_seconds": time.time() - started,
        "code_cells_executed": execution_count,
    })
    save_notebook(notebook, args.output)
    print(f"[runner] complete: {args.output}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
