# Database (SQL) Parsing Notes (RAG)

Notes for [6-databaseparsing.ipynb](6-databaseparsing.ipynb).

## 1. Big picture

A database is already **structured**: tables, columns, types and keys. The job is to turn rows into readable text, and to keep the links between tables that a plain table dump loses.

```
SQLite  →  query rows  →  Document(page_content, metadata)  →  Chunk  →  Embed  →  Vector store
```

Sample database: `data/databases/company.db`

| Table | Columns | Rows |
|---|---|---|
| `employees` | `id`, `name`, `role`, `department`, `salary` | 4 |
| `projects` | `id`, `name`, `status`, `budget`, `lead_id` | 4 |

`projects.lead_id` points to `employees.id`. This is only a convention here: the table does not declare a `FOREIGN KEY`.

## 2. Creating the sample database

`sqlite3` is built into Python, and the database is a single file.

```python
conn = sqlite3.connect("data/databases/company.db")   # creates the file if missing
cursor = conn.cursor()

cursor.execute('''CREATE TABLE IF NOT EXISTS employees
                  (id INTEGER PRIMARY KEY, name TEXT, role TEXT,
                   department TEXT, salary REAL)''')

cursor.executemany("INSERT OR REPLACE INTO employees VALUES (?, ?, ?, ?, ?)", employees)
conn.commit()      # without this, the inserts are not saved
```

- `IF NOT EXISTS` and `INSERT OR REPLACE` make the cells safe to re-run.
- `?` placeholders pass values safely. Never build SQL from user input with f-strings.

## 3. Method 1: `SQLDatabase` utility

```python
from langchain_community.utilities import SQLDatabase

db = SQLDatabase.from_uri("sqlite:///data/databases/company.db")

db.get_usable_table_names()   # ['employees', 'projects']
db.get_table_info()           # CREATE TABLE statements + 3 sample rows per table
db.run("SELECT department, AVG(salary) FROM employees GROUP BY department")
# "[('Analytics', 72000.0), ('Engineering', 100000.0), ('Operations', 88000.0)]"
```

It does **not** create `Document` objects. It is mainly for **text-to-SQL**: give `get_table_info()` to an LLM so it can write a query, then run that query.

`sqlite:///` followed by a relative path is resolved from the current working directory.

## 4. Method 2: custom SQL to `Document`

`sql_to_documents(db_path)` uses two strategies and returns **3 documents**.

### Strategy 1: one document per table

```python
cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")   # list tables
cursor.execute(f"PRAGMA table_info({table_name});")                    # col[1] is the column name
record = dict(zip(column_names, row))                                  # label each value
```

```
Table: employees
Columns: id, name, role, department, salary
Total Records: 4

Sample Reccords:
{'id': 1, 'name': 'Alice Johnson', 'role': 'Senior Developer', ...}
```

Metadata: `source`, `table_name`, `num_records`, `data_type: 'sql_table'`.

### Strategy 2: a relationship document

A `JOIN` puts related facts into the same sentence:

```sql
SELECT e.name, e.role, e.department, p.name, p.status, p.budget
FROM employees e
JOIN projects p ON p.lead_id = e.id
ORDER BY e.id, p.id
```

```
Alice Johnson (Senior Developer, Engineering) leads the project 'Website Redesign'. Status: In Progress. Budget: $50,000.
```

Without this, "What is the status of Alice's project?" needs two chunks matched through the number `lead_id = 1`, which embeddings do poorly.

Metadata: `source`, `data_type: 'sql_relationship'`, `num_records`.

> The saved notebook output shows only the 2 table documents. Running the current code returns 3, so re-run the cell to refresh the output.

## 5. Also available: `SQLDatabaseLoader`

The notebook imports it but does not use it yet. It makes **one document per row**.

```python
from langchain_community.document_loaders import SQLDatabaseLoader

docs = SQLDatabaseLoader("SELECT * FROM employees", db).load()    # 4 documents
```

```
page_content: id: 1
              name: Alice Johnson
              role: Senior Developer
              ...
metadata:     {}
```

Metadata is empty by default. Use mappers to choose both parts:

```python
docs = SQLDatabaseLoader(
    "SELECT * FROM employees",
    db,
    page_content_mapper=lambda row: f"{row['name']} is a {row['role']}",
    metadata_mapper=lambda row: {"id": row["id"]},
).load()
```

## 6. Limitations to fix before real use

| In the notebook | Problem | Better |
|---|---|---|
| `rows[:5]` | Rows after the fifth are never indexed | One document per row, or per small group |
| `SELECT *` then slice | Reads the whole table into memory | `LIMIT`, or `fetchmany()` in batches |
| Inner `JOIN` | Employees with no project are left out | `LEFT JOIN` and handle `NULL` |
| One relationship document | Grows with the data and gets split badly | One per employee or project |
| `f"SELECT * FROM {table_name}"` | Breaks on names with spaces or reserved words | Quote the name: `"{table_name}"` |
| All columns included | `salary` reaches the vector store and the LLM | Select only the columns you need |
| `Sample Reccords` | Typo ends up in the embedded text | `Sample Records` |

`get_table_info()` also includes sample rows, salaries among them. Set `sample_rows_in_table_info=0` in `from_uri()` to leave them out.

## 7. Embed the rows or query the database?

| Question | Best approach |
|---|---|
| "Who works on the chatbot?" | Retrieval over documents |
| "What is the total project budget?" | Text-to-SQL |
| "How many employees are in Engineering?" | Text-to-SQL |
| Data that changes often | Text-to-SQL (documents go stale until re-indexed) |

Retrieval returns a few similar chunks, so it cannot reliably count or add across all rows. When using text-to-SQL, connect with a **read-only** account, because the LLM writes the query.

## 8. Quick revision

1. Turn rows into labelled text, not bare tuples.
2. Use `JOIN` to keep relationships between tables.
3. `SQLDatabase` is for querying; `SQLDatabaseLoader` is for making documents.
4. Put table name and IDs in metadata for filtering.
5. Leave out sensitive columns.
6. Use retrieval to find facts, SQL to calculate them.
