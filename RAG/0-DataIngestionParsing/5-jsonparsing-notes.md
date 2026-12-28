# JSON and JSONL Parsing Notes (RAG)

Notes for [5-jsonparsing.ipynb](5-jsonparsing.ipynb).

## 1. Big picture

JSON is **nested**: objects inside lists inside objects. The main decision is which level becomes one `Document`. Here, one employee is one natural unit.

```
JSON / JSONL  →  pick the records  →  Document(page_content, metadata)  →  Chunk  →  Embed  →  Vector store
```

| File | Contents |
|---|---|
| `data/json_files/company_data.json` | `company`, a list of 4 `employees` (each with `skills` and `projects`), and `departments` (head, budget, employee IDs) |
| `data/json_files/events.jsonl` | 3 events: `timestamp`, `event`, `user_id` |

Install: `pip install langchain-community jq`

## 2. JSON vs JSONL

| | JSON | JSONL (JSON Lines) |
|---|---|---|
| Layout | One value for the whole file | One complete JSON value per line |
| Reading | Usually loaded all at once | Can be read line by line |
| Appending | Rewrite the file | Add a line |
| Typical use | Configs, API responses, nested records | Logs, events, training data |

## 3. Writing the sample files

```python
# JSON
with open('data/json_files/company_data.json', 'w', encoding='utf-8') as f:
    json.dump(json_data, f, indent=2)

# JSONL: one json.dumps() per line
with open('data/json_files/events.jsonl', 'w', encoding='utf-8') as f:
    for item in jsonl_data:
        f.write(json.dumps(item) + '\n')
```

`dump` writes to a file; `dumps` returns a string.

> **Bug in the notebook:** the JSON cell calls `json.dump(company_data, ...)`, but the variable is named `json_data`. On a fresh kernel this raises `NameError`. Use `json_data`, as above.

## 4. Method 1: `JSONLoader` with `jq_schema`

```python
from langchain_community.document_loaders import JSONLoader

docs = JSONLoader(
    file_path='data/json_files/company_data.json',
    jq_schema='.employees[]',   # one record per employee
    text_content=False,         # the records are objects, not plain strings
).load()                        # 4 documents
```

```
page_content: {"id": 1, "name": "Aarav Sharma", "role": "Senior Software Engineer", "skills": [...], "projects": [...]}
metadata:     {'source': '<absolute path>/company_data.json', 'seq_num': 1}
```

- `page_content` is the record as a JSON string.
- `source` is stored as an **absolute path**, so it differs between machines.
- `text_content=True` (the default) expects each result to be a string and fails on objects.

### jq patterns

| `jq_schema` | Returns |
|---|---|
| `.` | The whole file as one record |
| `.company` | `"TechNova Solutions"` |
| `.employees[]` | Each employee |
| `.employees[].name` | Each name |
| `.employees[].projects[]` | Each project (loses which employee it belongs to) |

### Adding useful metadata

```python
def add_metadata(record: dict, metadata: dict) -> dict:
    metadata["employee_id"] = record["id"]
    metadata["role"] = record["role"]
    return metadata

docs = JSONLoader(
    file_path='data/json_files/company_data.json',
    jq_schema='.employees[]',
    text_content=False,
    metadata_func=add_metadata,
).load()
```

## 5. Method 2: custom processing

```python
def process_json_intelligently(filepath: str) -> List[Document]:
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)

    documents = []
    for emp in data.get('employees', []):
        projects = [f"- {p['name']} (Status: {p['status']})" for p in emp.get('projects', [])]
        content = "\n".join([
            "Employee Profile:",
            f"Name: {emp['name']}",
            f"Role: {emp['role']}",
            f"Skills: {', '.join(emp['skills'])}",
            "Projects:",
            *(projects or ["- None"]),
        ])
        documents.append(Document(
            page_content=content,
            metadata={
                'source': filepath,
                'data_type': 'employee_profile',
                'employee_id': emp['id'],
                'employee_name': emp['name'],
                'role': emp['role'],
            },
        ))
    return documents          # 4 documents
```

Why do this: readable text instead of braces and quotes, plus metadata you can **filter** on.

This version differs slightly from the notebook:

- The notebook's indented f-string puts extra spaces inside `page_content`.
- For an employee with no projects (Sneha Reddy), the notebook leaves `Projects:` empty. This writes `- None`.
- `duration_months` is left out of both. Add it to the project line if users may ask about duration.

## 6. Not yet covered in the notebook

### Departments

Neither method loads `departments`, so questions about budgets or department heads cannot be answered. This turns each department into a record and keeps its name:

```python
docs = JSONLoader(
    file_path='data/json_files/company_data.json',
    jq_schema='.departments | to_entries[] | {department: .key} + .value',
    text_content=False,
).load()                      # 3 documents
```

`employee_ids` are only numbers. To answer "who works in engineering?" reliably, replace them with names before creating the documents.

### Loading JSONL

The notebook writes `events.jsonl` but does not load it yet:

```python
docs = JSONLoader(
    file_path='data/json_files/events.jsonl',
    jq_schema='.',
    json_lines=True,          # each line is a separate record
    text_content=False,
).load()                      # 3 documents
```

## 7. Comparison

| | `JSONLoader` | Custom processing |
|---|---|---|
| Code | A few lines | More |
| `page_content` | Raw JSON string | Text you design |
| Metadata | `source`, `seq_num` (more with `metadata_func`) | Anything you want |
| Joining related data | Limited to what jq can express | Full control |
| Use when | Quick loading, clean records | Nested data, better retrieval |

## 8. Quick revision

1. Choose the level that becomes one `Document`.
2. `jq_schema` selects records; `.employees[]` means each item in the list.
3. Set `text_content=False` for objects.
4. Use `json_lines=True` for `.jsonl`.
5. Put IDs, names and types in metadata for filtering.
6. Flattening nested data can lose the parent; copy the parent's name into the child record.
