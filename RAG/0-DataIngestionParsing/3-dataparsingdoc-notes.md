# Word Document Parsing Notes (RAG)

Notes for [3-dataparsingdoc.ipynb](3-dataparsingdoc.ipynb).

## 1. Big picture

Turn a Word file into `Document` objects that can be chunked and embedded.

```
DOCX  →  Load  →  (Chunk if needed)  →  Embed  →  Vector store
       (covered)       (next)           (next)      (next)
```

Sample file: `data/word_files/proposal.docx` (a RAG project proposal with headings, lists, one table and a text diagram).

## 2. Two loaders

```python
from langchain_community.document_loaders import (
    Docx2txtLoader,
    UnstructuredWordDocumentLoader,
)
```

Install: `pip install langchain-community docx2txt "unstructured[docx]"`

### Method 1: `Docx2txtLoader`

```python
docs = Docx2txtLoader("data/word_files/proposal.docx").load()

print(len(docs))         # 1
print(docs[0].metadata)  # {'source': 'data/word_files/proposal.docx'}
```

The whole file becomes **one `Document`** of plain text. You do the chunking yourself.

### Method 2: `UnstructuredWordDocumentLoader`

```python
loader = UnstructuredWordDocumentLoader(
    "data/word_files/proposal.docx", mode="elements"
)
elements = loader.load()

print(len(elements))  # 63
```

Each heading, paragraph, list item or table becomes its **own `Document`**.

Without `mode="elements"`, the default (`mode="single"`) returns one `Document`.

### The three modes

| Mode | How it splits | Result on the sample file | Metadata | Use when |
|---|---|---|---|---|
| `"single"` (default) | No splitting | 1 document (6,575 characters) | `source` only | You only need the text and will chunk it yourself |
| `"elements"` | One `Document` per element | 63 documents | `category`, `style_name`, `element_id` and more | Headings, lists or tables matter |
| `"paged"` (deprecated) | One `Document` per page | 1 document (6,577 characters) | Mixed from all elements, so not reliable | Avoid in new code |

```python
path = "data/word_files/proposal.docx"

UnstructuredWordDocumentLoader(path).load()                   # single
UnstructuredWordDocumentLoader(path, mode="elements").load()  # elements
UnstructuredWordDocumentLoader(path, mode="paged").load()     # paged
```

The sample file probably came back as one document in `paged` mode because no page numbers were detected. Word files don't store fixed pages the way PDFs do. The replacement is `chunking_strategy="by_page"`.

## 3. Comparison

| Feature | `Docx2txtLoader` | `UnstructuredWordDocumentLoader` (elements) |
|---|---|---|
| Output | 1 document | 63 elements |
| Keeps structure | No | Yes |
| Metadata | `source` only | Category, style, parent, filename and more |
| Tables | Flattened text | `Table` element with `text_as_html` |
| Setup | Light | Heavier |
| Use when | You only need the text | Headings, lists or tables matter |

## 4. Element types in the sample

| `category` | Count | What it was |
|---|---|---|
| `ListItem` | 32 | Bullet points |
| `UncategorizedText` | 12 | Includes lines of the text diagram and the week-by-week timeline |
| `Title` | 11 | Document title and headings |
| `NarrativeText` | 7 | Paragraphs |
| `Table` | 1 | Feature table |

```python
for doc in elements:
    print(doc.metadata.get("category"), "|", doc.page_content[:100])
```

## 5. Useful metadata

| Key | Meaning |
|---|---|
| `category` | Element type |
| `style_name` | Word style, such as `Title`, `Heading 1` or `normal` |
| `category_depth` | Level in the hierarchy (0 is the top) |
| `element_id` | Unique ID of the element |
| `parent_id` | ID of the heading the element sits under (not on every element) |
| `text_as_html` | Table with rows and columns kept (tables only) |

## 6. Chunking with `mode="elements"`

The instructor's point: elements mode already does most of the splitting, and you can add your own chunking strategy on top if needed.

The split follows **document structure, not size**, so check the results:

- Many elements are very short (a heading or one bullet) and carry little meaning when embedded alone.
- The text diagram is broken into separate lines.
- One way to fix this is to group the content under each heading:

```python
from langchain_community.vectorstores.utils import filter_complex_metadata

chunked = UnstructuredWordDocumentLoader(
    "data/word_files/proposal.docx",
    mode="elements",
    chunking_strategy="by_title",
    max_characters=1000,
).load()

# Some vector stores (e.g. Chroma) reject list values such as `languages`
chunked = filter_complex_metadata(chunked)
```

This snippet is an extra and is not in the notebook.

## 7. Quick revision

1. `Docx2txtLoader` gives one plain-text `Document`.
2. `UnstructuredWordDocumentLoader` with `mode="elements"` gives one `Document` per element.
3. Metadata such as `category` lets you filter or group elements.
4. Tables keep their layout in `text_as_html`.
5. Elements are not sized chunks; merge the small ones before embedding.
