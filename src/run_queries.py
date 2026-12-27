"""Run every query in sql/ and save the answers to reports/sql_results.md.

Run from the project folder:  python -m src.run_queries
"""

import duckdb
import pandas as pd

from src import config


def to_markdown(table):
    """Turn a query result into a Markdown table that GitHub can display."""
    def show(value):
        if pd.isna(value):
            return ""
        if isinstance(value, pd.Timestamp):
            return f"{value:%Y-%m-%d}"
        if isinstance(value, float):
            return f"{value:,.2f}".rstrip("0").rstrip(".")
        return str(value)

    lines = ["| " + " | ".join(table.columns) + " |", "|" + "---|" * len(table.columns)]
    for row in table.itertuples(index=False):
        lines.append("| " + " | ".join(show(value) for value in row) + " |")
    return "\n".join(lines)


def get_question(sql):
    """Read the business question from the comment at the top of a query."""
    words = []
    for line in sql.splitlines():
        text = line.removeprefix("--").strip()
        if text.startswith("Shows:"):
            break
        words.append(text)
    return " ".join(words).removeprefix("Question:").strip()


def main():
    report = ["# SQL results", "", "Created by `python -m src.run_queries`."]
    # Read-only, so running a query can never change the data.
    with duckdb.connect(str(config.DATABASE), read_only=True) as connection:
        for path in sorted(config.SQL_DIR.glob("*.sql")):
            sql = path.read_text(encoding="utf-8")
            table = connection.execute(sql).df()
            report += ["", f"## {get_question(sql)}", "",
                       f"Query: [{path.name}](../sql/{path.name})", "", to_markdown(table)]
            print(f"{path.name}: {len(table)} rows")
    output = config.PROJECT_ROOT / "reports" / "sql_results.md"
    output.write_text("\n".join(report) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
