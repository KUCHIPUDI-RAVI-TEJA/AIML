# CSV and Excel Parsing Notes (RAG)

Notes for [4-csvexcelparsing.ipynb](4-csvexcelparsing.ipynb).

## 1. Big picture

Tables need different handling from prose. A value such as `999.99` means nothing without its column name, so the goal is to keep **headers next to values** in each `Document`.

```
CSV / XLSX  →  Load  →  Document(page_content, metadata)  →  Chunk  →  Embed  →  Vector store
```

Sample files (created by the notebook with pandas):

| File | Contents |
|---|---|
| `data/structured_files/products.csv` | 5 products: `Product`, `Category`, `Price`, `Stock`, `Description` |
| `data/structured_files/inventory.xlsx` | Sheet `Products` (same 5 rows) and sheet `Summary` (totals per category) |

Install: `pip install pandas openpyxl langchain-community "unstructured[xlsx]" msoffcrypto-tool`

## 2. Creating the sample data

```python
df = pd.DataFrame(data)
df.to_csv("data/structured_files/products.csv", index=False)

with pd.ExcelWriter("data/structured_files/inventory.xlsx") as writer:
    df.to_excel(writer, sheet_name="Products", index=False)
    pd.DataFrame(summary_data).to_excel(writer, sheet_name="Summary", index=False)
```

`index=False` stops pandas writing its row numbers as an extra column. `ExcelWriter` is needed to put several sheets in one file.

## 3. CSV processing

### Method 1: `CSVLoader` (one row = one Document)

```python
from langchain_community.document_loaders import CSVLoader

docs = CSVLoader(
    file_path="data/structured_files/products.csv",
    encoding="utf-8",
    csv_args={"delimiter": ",", "quotechar": '"'},
).load()                      # 5 documents
```

```
page_content:
Product: Laptop
Category: Electronics
Price: 999.99
Stock: 50
Description: High-performance laptop with 16GB RAM and 512GB SSD

metadata: {'source': 'data/structured_files/products.csv', 'row': 0}
```

Every row carries its own column names, so it can be understood alone. Good for record lookups; weak for questions across rows ("which is the cheapest?").

### Method 2: custom processing with pandas

```python
def process_csv_intelligently(filepath: str) -> List[Document]:
    df = pd.read_csv(filepath)
    documents = []
    for idx, row in df.iterrows():
        content = (
            "Product Information:\n"
            f"Name: {row['Product']}\n"
            f"Category: {row['Category']}\n"
            f"Price: ${row['Price']}\n"
            f"Stock: {row['Stock']} units\n"
            f"Description: {row['Description']}"
        )
        documents.append(Document(
            page_content=content,
            metadata={
                "source": filepath,
                "row_index": idx,
                "product_name": row["Product"],
                "category": row["Category"],
                "price": row["Price"],
                "data_type": "product_info",
            },
        ))
    return documents
```

Still one Document per row, but you control the wording and the metadata. `category` and `price` can then be used as **filters** at retrieval time.

> The notebook uses an indented triple-quoted f-string, so the leading spaces end up inside `page_content`. The joined strings above avoid that.

### Method 3: `UnstructuredCSVLoader`

```python
from langchain_community.document_loaders import UnstructuredCSVLoader

docs = UnstructuredCSVLoader(
    file_path="data/structured_files/products.csv",
    mode="elements",
).load()                      # 1 document
```

The whole CSV comes back as **one `Table` element**, not one per row (the notebook's "one per row" message is wrong here).

- `page_content`: all cells flattened into one line
- `metadata["text_as_html"]`: the table with rows and columns kept

## 4. Excel processing

### Method 1: pandas (one sheet = one Document)

```python
def process_excel_with_pandas(filepath: str) -> List[Document]:
    documents = []
    excel_file = pd.ExcelFile(filepath)
    for sheet_name in excel_file.sheet_names:
        df = pd.read_excel(filepath, sheet_name=sheet_name)

        content = f"Sheet: {sheet_name}\n"
        content += f"Columns: {', '.join(df.columns)}\n"
        content += f"Rows: {len(df)}\n\n"
        content += df.to_string(index=False)

        documents.append(Document(
            page_content=content,
            metadata={
                "source": filepath,
                "sheet_name": sheet_name,
                "num_rows": len(df),
                "num_columns": len(df.columns),
                "data_type": "excel_sheet",
            },
        ))
    return documents              # 2 documents
```

Fine for small sheets. A large sheet becomes a huge Document, and splitting it later separates rows from the header. For big sheets, build one Document per row or per group of rows, repeating the column names.

### Method 2: `UnstructuredExcelLoader`

```python
from langchain_community.document_loaders import UnstructuredExcelLoader

docs = UnstructuredExcelLoader(
    "data/structured_files/inventory.xlsx",
    mode="elements",
).load()                          # 2 documents
```

One `Table` element per sheet here. Useful metadata: `page_name` (sheet name), `page_number`, `category`, `text_as_html`.

## 5. Comparison

| Loader | Output on the sample | Structure kept | Use when |
|---|---|---|---|
| `CSVLoader` | 5 docs (per row) | Column name beside each value | Record lookups |
| Custom pandas (CSV) | 5 docs (per row) | Your template plus rich metadata | Q&A with filtering |
| `UnstructuredCSVLoader` | 1 doc | HTML table in metadata | You want the whole table |
| Custom pandas (Excel) | 2 docs (per sheet) | Aligned text table | Small multi-sheet files |
| `UnstructuredExcelLoader` | 2 docs (per table) | HTML table in metadata | Messier workbooks |

## 6. Watch out: the sample `Summary` sheet is wrong

The totals are typed by hand and do not match the product rows:

| Category | Sheet says (items / value) | Actual from `Products` |
|---|---|---|
| Electronics | 3 / 1389.97 | 2 / 1299.98 |
| Accessories | 2 / 109.98 | 3 / 199.97 |

("Value" here is the sum of unit prices, ignoring stock.) A RAG system would repeat these numbers as fact. Compute summaries from the data instead:

```python
summary = df.groupby("Category", as_index=False).agg(
    Total_Items=("Product", "count"),
    Total_Value=("Price", "sum"),
)
```

## 7. Quick revision

1. Keep column names with values.
2. `CSVLoader` gives one `Document` per row.
3. Custom pandas code gives control over content and metadata.
4. The `Unstructured*` loaders return tables as elements, with layout in `text_as_html`.
5. For Excel, read every sheet and record `sheet_name` in metadata.
6. Totals and comparisons are unreliable with plain retrieval; precompute them or query the data with pandas or SQL.
