import os
import re
import sqlite3

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from langchain_deepseek import ChatDeepSeek

DB = "tickets.db"

SCHEMA = """
Table tickets(id INTEGER, created_month TEXT, category TEXT, priority TEXT,
              status TEXT, resolution_hours REAL, team TEXT)
created_month values like 2026-07. category: network, account, hardware, software.
priority: low, normal, high, critical. status: open, resolved.
team: service-desk, infrastructure, security.
"""

def seed():
    con = sqlite3.connect(DB)
    con.execute("DROP TABLE IF EXISTS tickets")
    con.execute("""CREATE TABLE tickets(id INTEGER, created_month TEXT, category TEXT,
                   priority TEXT, status TEXT, resolution_hours REAL, team TEXT)""")
    rows = []
    months = ["2026-07", "2026-08", "2026-09", "2026-10", "2026-11", "2026-12"]
    cats = ["network", "account", "hardware", "software"]
    teams = {"network": "infrastructure", "account": "service-desk",
             "hardware": "service-desk", "software": "security"}
    tid = 1000
    for mi, month in enumerate(months):
        for ci, cat in enumerate(cats):
            for k in range(6 + mi + ci):
                tid += 1
                priority = ["low", "normal", "high", "critical"][(tid + k) % 4]
                status = "open" if (tid % 7 == 0) else "resolved"
                hours = round(2 + ((tid * 7) % 40) + (10 if priority == "critical" else 0), 1)
                rows.append((tid, month, cat, priority, status, hours, teams[cat]))
    con.executemany("INSERT INTO tickets VALUES (?,?,?,?,?,?,?)", rows)
    con.commit()
    con.close()
    print(f"seeded {len(rows)} tickets")

def safe_sql(sql: str) -> str:
    sql = sql.strip().strip("`").removeprefix("sql").strip().rstrip(";")
    if not re.match(r"(?is)^select\b", sql):
        raise ValueError("only SELECT queries are allowed")
    if re.search(r"(?i)\b(insert|update|delete|drop|alter|create|attach|pragma)\b", sql):
        raise ValueError("write or admin keywords are blocked")
    if ";" in sql:
        raise ValueError("one statement only")
    if "limit" not in sql.lower():
        sql += " LIMIT 50"
    return sql

def ask(question: str):
    llm = ChatDeepSeek(model="deepseek-chat", api_key=os.environ["DEEPSEEK_API_KEY"])
    prompt = (f"Write one SQLite SELECT query answering this question. "
              f"Return only the SQL, no explanation.\n\n{SCHEMA}\nQuestion: {question}")
    sql = safe_sql(llm.invoke(prompt).content)
    print("SQL:", sql)
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)  # read-only connection
    con.execute("PRAGMA query_only = ON")
    rows = con.execute(sql).fetchall()
    cols = [d[0] for d in con.execute(sql).description]
    con.close()
    print(cols)
    for row in rows:
        print(row)
    # Chart when the result is label plus number
    if rows and len(cols) >= 2 and isinstance(rows[0][1], (int, float)):
        labels = [str(r[0]) for r in rows]
        values = [r[1] for r in rows]
        plt.figure(figsize=(8, 4))
        plt.bar(labels, values)
        plt.title(question)
        plt.xticks(rotation=30, ha="right")
        plt.tight_layout()
        plt.savefig("chart.png")
        print("chart saved to chart.png")
    explain = llm.invoke(
        f"Question: {question}\nSQL: {sql}\nResult columns: {cols}\nRows: {rows}\n"
        "Answer in two sentences, numbers must match the rows exactly."
    )
    print("Answer:", explain.content)

if __name__ == "__main__":
    seed()
    ask("How many tickets were created per month?")
    ask("Which category has the highest average resolution hours?")
