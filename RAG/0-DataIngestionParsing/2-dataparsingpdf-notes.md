# PDF Parsing Notes (RAG)

Notes for [2-dataparsingpdf.ipynb](2-dataparsingpdf.ipynb).

## 1. Big picture

Turn a PDF into clean, searchable chunks that still know which page they came from.

```
PDF  →  Load pages  →  Clean text  →  Split into chunks + metadata  →  Embed  →  Vector store
        (covered here) (covered here) (covered here)                   (next)    (next)
```

Sample file: `data/pdf/Attention.pdf` ("Attention Is All You Need", 11 pages).

## 2. Loading PDFs

Both loaders return a list with **one `Document` per page**.

```python
from langchain_community.document_loaders import PyPDFLoader, PyMuPDFLoader

pages = PyPDFLoader("data/pdf/Attention.pdf").load()
pages = PyMuPDFLoader("data/pdf/Attention.pdf").load()

print(len(pages))          # 11
print(pages[0].metadata)   # source, title, author, page, total_pages, ...
```

| Feature | `PyPDFLoader` | `PyMuPDFLoader` |
|---|---|---|
| Main strength | Simple and reliable | Fast |
| Text extraction | Basic | Good |
| Page numbers | Preserved | Preserved |
| Image extraction | Supported, but slower | Supported |
| Install | `pip install pypdf` | `pip install pymupdf` |
| Use when | Standard text PDFs | Large PDFs or many files |

**Watch out:** `metadata["page"]` starts at **0**, so the first page is `page: 0`.

`UnstructuredPDFLoader` is imported in the notebook but not used.

## 3. Why PDFs are hard to parse

- Text is stored in complex ways, not as simple text
- Formatting can break
- Scanned pages are images and need OCR
- Extraction leaves artifacts, such as extra line breaks and ligatures

## 4. Cleaning the text

```python
def clean_text(text):
    text = " ".join(text.split())         # collapse spaces and line breaks
    text = text.replace("\ufb01", "fi")   # ligature ﬁ → fi
    text = text.replace("\ufb02", "fl")   # ligature ﬂ → fl
    return text
```

A **ligature** is two letters stored as one character. "overﬁtting" with a ligature does not match a search for "overfitting", so it should be replaced.

**Watch out**

- `text.replace("fi", "fi")` with normal letters does nothing. Use the codes `\ufb01` and `\ufb02`. The standalone `clean_text()` in the notebook still has this problem; the class version is correct.
- Cleaning does not fix spelling or remove page footers such as "Page 1 of 10".
- Collapsing whitespace also removes paragraph breaks, so the splitter can no longer split on paragraphs.

## 5. `SmartPDFProcessor`

This class combines all the steps:

| Step | What happens |
|---|---|
| 1. Load | Read pages with `PyMuPDFLoader` |
| 2. Clean | Run `_clean_text()` on each page |
| 3. Filter | Skip pages with fewer than 50 characters |
| 4. Split | `RecursiveCharacterTextSplitter`, `chunk_size=1000`, `chunk_overlap=100`, splitting on spaces |
| 5. Add metadata | Attach page details to every chunk |

```python
processor = SmartPDFProcessor(chunk_size=1000, chunk_overlap=100)
smart_chunks = processor.process_pdf("data/pdf/Attention.pdf")
```

**Metadata set by the class**

| Key | Meaning |
|---|---|
| `page` | Page number, starting at **1** (overwrites the loader's 0-based value) |
| `total_pages` | Pages in the PDF |
| `chunk_method` | Label for how the chunk was made |
| `char_count` | Characters in the **whole cleaned page**, not the chunk |

`**page.metadata` copies the loader's original metadata (source, title, author) into each chunk too.

Pages are split one at a time, so a chunk never crosses a page boundary. This keeps page numbers accurate, but a sentence that runs onto the next page gets cut.

## 6. Common mistake

```
'function' object has no attribute 'strip'
```

This came from writing `clean_text` (the function) instead of `cleaned_text` (the string). After changing a class, re-run its cell **and** the cell that creates the object; otherwise the object keeps the old code.

## 7. Quick revision

1. PDF loaders return one `Document` per page.
2. `PyPDFLoader` for simple cases; `PyMuPDFLoader` for speed and better text.
3. Clean before splitting: whitespace first, then ligatures.
4. Scanned PDFs need OCR.
5. Keep page metadata so answers can point to their source.
