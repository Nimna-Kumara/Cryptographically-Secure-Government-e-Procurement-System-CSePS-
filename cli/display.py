"""
cli/display.py
Pretty-print helpers for the CLI.
"""

LINE = "─" * 65


def header(title: str):
    print(f"\n{'═' * 65}")
    print(f"  {title}")
    print(f"{'═' * 65}")


def section(title: str):
    print(f"\n{LINE}")
    print(f"  {title}")
    print(LINE)


def ok(msg: str):
    print(f"  ✅  {msg}")


def error(msg: str):
    print(f"  ❌  {msg}")


def info(msg: str):
    print(f"  ℹ️   {msg}")


def warn(msg: str):
    print(f"  ⚠️   {msg}")


def table(rows: list[dict], keys: list[str] | None = None):
    if not rows:
        print("  (no records)")
        return
    keys = keys or list(rows[0].keys())
    col_w = {k: max(len(str(k)), max(len(str(r.get(k, ""))) for r in rows)) for k in keys}
    header_line = "  " + "  ".join(str(k).ljust(col_w[k]) for k in keys)
    print(header_line)
    print("  " + "  ".join("-" * col_w[k] for k in keys))
    for row in rows:
        print("  " + "  ".join(str(row.get(k, "")).ljust(col_w[k]) for k in keys))


def prompt(msg: str) -> str:
    return input(f"  {msg}: ").strip()


def menu(options: list[str]) -> str:
    for i, opt in enumerate(options, 1):
        print(f"    [{i}] {opt}")
    print(f"    [0] Back / Exit")
    return input("  Choose: ").strip()
