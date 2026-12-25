# Data Ingestion Notes (RAG)

Notes for [1-dataingestion.ipynb](1-dataingestion.ipynb).

## 1. Big picture

Data ingestion is the first stage of RAG: get raw files into small, searchable pieces.

```
Raw files  →  Load as Documents  →  Split into chunks  →  Embed  →  Vector store
              (covered here)        (covered here)        (next)    (next)
```

## 2. The `Document` object

LangChain's loaders return data as `Document` objects. Each has two main parts:

| Part | What it holds |
|---|---|
| `page_content` | The text that gets embedded and searched |
| `metadata` | A dictionary of facts about the text (source, page, author, any custom field) |

```python
from langchain_core.documents import Document

doc = Document(
    page_content="This is the main content that will be embedded and searched.",
    metadata={"source": "example.txt", "page": 1, "author": "Krish Naik"},
)
```

**Why metadata matters**

- Filter search results
- Track where an answer came from
- Give extra context in responses
- Debug and audit

## 3. Loading text files

### One file: `TextLoader`

```python
from langchain_community.document_loaders import TextLoader

loader = TextLoader("data/text_files/python_intro.txt", encoding="utf-8")
documents = loader.load()
```

- `load()` returns a **list**, even for one file, so use `documents[0]`.
- `metadata["source"]` is filled in with the file path automatically.
- Set `encoding="utf-8"`, especially on Windows, to avoid decoding errors.

### Many files: `DirectoryLoader`

```python
from langchain_community.document_loaders import DirectoryLoader

dir_loader = DirectoryLoader(
    "data/text_files",
    glob="**/*.txt",                      # which files to match
    loader_cls=TextLoader,                # loader used for each file
    loader_kwargs={"encoding": "utf-8"},  # arguments passed to that loader
    show_progress=True,
)
documents = dir_loader.load()
```

`**/*.txt` is a **glob pattern**, not a regex. It means "every `.txt` file in this folder and its subfolders".

| Advantages | Disadvantages |
|---|---|
| Loads many files at once | One loader class handles every matched file, so use one file type per loader |
| Supports glob patterns | Limited error handling per file |
| Shows progress | `load()` can use a lot of memory on large folders |
| Scans subfolders | |

## 4. Splitting text into chunks

**Why split?** Models have token limits, and small, focused chunks make search results more precise.

| Setting | Meaning |
|---|---|
| `chunk_size` | Target maximum size of a chunk |
| `chunk_overlap` | Maximum text repeated between neighbouring chunks, so context isn't lost at the cut |
| `length_function` | How size is measured (`len` = characters) |

| Method | Use it on | Returns |
|---|---|---|
| `split_text(text)` | A string | List of strings (no metadata) |
| `split_documents(docs)` | A list of `Document`s | List of `Document`s, **metadata kept** |

In a real RAG pipeline, prefer `split_documents()` so each chunk still knows its source.

### Method 1: `CharacterTextSplitter`

Splits on **one** separator, then merges small pieces up to `chunk_size`.

```python
char_splitter = CharacterTextSplitter(
    separator="\n", chunk_size=200, chunk_overlap=20, length_function=len
)
char_chunks = char_splitter.split_text(text)
```

**Watch out:** chunks can be larger than `chunk_size`. If a paragraph has no separator inside it, it stays whole. That is why the notebook warned about chunks of 367 and 366 characters with a limit of 200.

### Method 2: `RecursiveCharacterTextSplitter` (recommended)

Tries separators **in order**, moving to the next only when a piece is still too big:

`"\n\n"` paragraph → `"\n"` line → `" "` word → `""` character

```python
recursive_splitter = RecursiveCharacterTextSplitter(
    separators=["\n\n", "\n", " ", ""],
    chunk_size=200, chunk_overlap=20, length_function=len,
)
recursive_chunks = recursive_splitter.split_text(text)
```

It keeps chunks within the limit while preserving as much structure as possible. It can still cut mid-sentence when a paragraph is longer than `chunk_size`.

### Method 3: `TokenTextSplitter`

Measures size in **tokens**, the units a model actually reads.

```python
token_splitter = TokenTextSplitter(chunk_size=50, chunk_overlap=10)
token_chunks = token_splitter.split_text(text)
```

To count tokens, use the same encoding as the splitter (default `gpt2`):

```python
import tiktoken

encoding = tiktoken.get_encoding("gpt2")
print(len(encoding.encode(chunk)))   # tokens
print(len(chunk))                    # characters
```

For newer OpenAI embedding models, set `encoding_name="cl100k_base"` in the splitter and use the same name when counting.

### Comparison

Results are for `machine_learning.txt`.

| Splitter | Setting | Chunks | Pros | Cons | Use when |
|---|---|---|---|---|---|
| Character | 200 chars | 8 | Simple, predictable | Can exceed `chunk_size` | Text has clear delimiters |
| **Recursive** | 200 chars | 12 | Respects structure, stays within the limit | Slightly more complex | **Default for most text** |
| Token | 50 tokens | 8 | Matches model token limits | Slower, cuts mid-sentence | Token limits are strict |

## 5. Quick revision

1. `Document` = `page_content` + `metadata`.
2. `TextLoader` loads one file; `DirectoryLoader` loads many. Both return a list.
3. Start with `RecursiveCharacterTextSplitter`.
4. `len(text)` counts characters, not tokens.
5. Use `split_documents()` to keep metadata.
6. `langchain-community` shows a deprecation warning: it is no longer actively maintained. The code still works, but expect to move to standalone packages later.
