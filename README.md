# AI data analyst agent

Ask a question in English, get SQL, the result rows, a chart, and a plain English answer with numbers that match the database.

Safety is in code, not in the prompt. Only SELECT statements pass, write and admin keywords are blocked, one statement only, a LIMIT is added when missing, and the SQLite connection itself is read-only with query_only on. The model writes the query, it never gets write access.

Seed data is a support ticket table, months, categories, priorities, teams, resolution hours. Run: pip install -r requirements.txt, set DEEPSEEK_API_KEY, then python analyst.py.
