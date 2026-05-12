# tsql-to-databricks-llm-rag-translator
AI-powered engine that transforms legacy T-SQL into modern Databricks SQL using Retrieval-Augmented Generation (RAG), Large Language Models (LLM reasoning), and deterministic validators for safe, reliable migration.

# T-SQL to Databricks LLM + RAG Translator

This project demonstrates my ability to design and implement AI-driven, production-oriented solutions that combine LLM reasoning, a custom RAG pipeline, SQL transformation, and deterministic validation. It reflects the technical range I can bring to Data, AI, and Software Engineering teams.

## What this project shows about my skills

- LLM Engineering: two-stage generation (draft + repair), grounded inference, controlled use of the model.
- Custom RAG Design: a retrieval layer from scratch (corpus design, chunking, embeddings, search, and citation wiring).
- Data Engineering: SQL parsing, dialect migration, schema alignment, legacy-to-cloud modernization patterns.
- Software Engineering: modular architecture, validation layers, clean separation of concerns.
- Cloud & AI Tooling: Azure OpenAI, embeddings, retrieval pipelines, scalable execution patterns.
- Problem-Solving: turning ambiguous legacy SQL into reliable, testable, cloud-compatible output.

## How the system works

1. Retrieval layer (RAG)  
   - Indexes a Databricks reference corpus (documentation, patterns, compatibility rules).  
   - Uses embeddings + similarity search to fetch only the most relevant guidance for each query.  

2. Language Large Models  
   - Uses the LLM with retrieved context to generate an initial Databricks SQL draft.  
   - Applies deterministic fixes, validates syntax, and only calls the LLM again when validator signals require it.

This design keeps output grounded, consistent, and migration-ready.

## Example

**Input (T-SQL)**  
```sql
SELECT TOP 10 * FROM Sales WITH (NOLOCK)
```

**Output (Databricks)**  
```sql
SELECT * FROM Sales LIMIT 10;
```

## Why this matters

The architecture follows the same principles used in real-world AI systems:
a custom RAG layer to ground the model, deterministic validators to protect correctness, and clear separation between AI and rule-based logic.

## Tech Stack

Python · Azure OpenAI · Custom RAG pipeline (corpus + chunking + embeddings + retrieval) · SQL Normalization · Validation Pipelines

## My role

I designed and implemented the end-to-end system: the RAG pipeline from scratch, LLM prompts, retrieval logic, deterministic validators, and the two-stage translation mechanism.

# Streamlit UI Overview

# To run the front-end
pip install streamlit 
pip install pandas
pip install openai

streamlit run src/app.py

The `app.py` provides a **visual frontend** for the Databricks Translator pipeline.  
It's divided into three main zones:

---

## Sidebar (Control Panel)

This is the main control area where you interact with the pipeline.

| **Feature** | **Description** |
|--------------|-----------------|
| **Upload SQL** | Upload `.sql` files — they're automatically saved into `scripts_input/` for processing. |
| **Run Orchestrator** | Calls `process_all_inputs()` from `orchestrator.py`, triggering the full end-to-end translation pipeline. |
| **Refresh Button** | Refreshes the UI (reloads `output/` and `manifests/` folders). Useful after new runs. |
| **ROOT / OUTPUT Paths** | Displays fixed folder paths used by all modules for transparency. |

*If there are no outputs yet, the sidebar remains active and the main area shows a "Getting Started" info message (no more blank screen).*

---

## Main Tabs (Results Viewer)

Once the orchestrator runs and produces outputs, the main area displays the following tabs:

| **Tab** | **Purpose** |
|----------|--------------|
| **Final (SQL-only)** | Displays the clean, deployable Databricks SQL file — only translated code, minimal comments.<br>**File:** `output/final/<base>_databricks.sql` |
| **Documented (Explain)** | Displays the annotated version with citations, TODOs, and fix summaries.<br>**File:** `output/final/<base>/explain_summary.sql` |
| **Not Translated** | Shows skipped blocks (`EXEC`, `USE`, `SET`, comments, etc.).<br>**File:** `output/final/<base>/not_translated.sql` |
| **Parts & Index** | Lists how the original T-SQL file was split using `output/splitter/<base>/parts.json`.<br>Shows:<br>• category (translate / don't translate)<br>• object_type (view / procedure)<br>• reason<br>• name<br>Also lists the raw pieces in `translate/` and `dont_translate/`. |
| **Stages Browser** | Lets you explore intermediate results for each stage (`detector`, `retrieve`, `validator`, etc.). You can select a stage → choose a file → view or download its content. |
| **Diagnostics** | Displays system paths, last orchestrator run status, and the tail of `logs/main.log` for debugging. |

---

## Pipeline Stages (Backend Process Flow)

When you click **Run Orchestrator**, the backend executes the following sequence:

### 1. Splitter
**Input:** `scripts_input/<file>.sql`  
**Output:** `output/splitter/<base>/`  
- `parts.json` → metadata per part (index, type, reason)  
- `translate/` → pieces to be processed  
- `dont_translate/` → pieces to be preserved as-is  

**Purpose:** separates `CREATE VIEW` / `CREATE PROCEDURE` from metadata or admin commands.

---

### 2. Detector
**Input:** each "translate" block  
**Output:** `output/detector/<base>/part_####.json`  

Extracts object name (`vw_*` or `usp_*`), confirms type, and flags patterns (e.g., `TOP`, `TRY/CATCH`, etc.).

---

### 3. Retriever (RAG)
**Input:** text of that SQL object  
**Output:** `output/retrieve/<base>/part_####.json`  

Uses embeddings from `embed.py` to find relevant Databricks documentation chunks (from your corpus).  
Returns top chunks + citations.

---

### 4. Translator – Pass 1
**Input:** SQL + retrieved docs  
**Output:**  
- `output/translator_pass1/<base>/part_####.sql`  
- `output/translator_pass1/<base>/part_####_meta.json`  

Generates a **draft Databricks SQL translation** using the LLM (e.g., Azure Chat model).

---

### 5. Validator
**Input:** draft SQL  
**Output:** `output/validator/<base>/part_####.json`  

Adds deterministic signals (e.g., warnings like "`TOP → LIMIT`", "missing `SECURITY INVOKER`") for the next phase.

---

### 6. Translator – Pass 2
**Input:** draft SQL + validation signals  
**Output:**  
- `output/translator_pass2/<base>/part_####.sql` → clean final code  
- `output/translator_pass2/<base>/part_####_doc.sql` → annotated version  

Repairs deterministic issues, applies normalization, and finalizes fixes.

---

### 7. Assembly
Collects and consolidates outputs into final deliverables:

| **Type** | **File** |
|-----------|-----------|
| Clean SQL | `output/final/<base>_databricks.sql` |
| Annotated SQL | `output/final/<base>/explain_summary.sql` |
| Skipped Blocks | `output/final/<base>/not_translated.sql` |
| Summary Manifest | `output/manifests/<base>.json` |

---

**Summary:**  
This Streamlit frontend provides a **complete visualization layer** for the Databricks translator pipeline — from uploading `.sql` inputs to exploring intermediate results and final translations, all styled in Databricks red.

## Project Directory Structure

All modules, outputs, and configuration files are organized under the project root:

```
project/
│
├─ scripts_input/
│    └─ <base>.sql
│
├─ corpus/
│    ├─ commands/  datatypes/  scripting/     (Markdown sources)
│    ├─ chunks/                        (Phase-3 output)
│    │    └─ <DocName>.jsonl
│    └─ .rag/                          (Phase-3 manifest)
│         └─ chunk_manifest.json
│
├─ output/
│    ├─ splitter/<base>/
│    │    ├─ parts.json
│    │    ├─ preamble.sql                 (optional)
│    │    ├─ translate/part_0001.sql ...
│    │    └─ dont_translate/part_0002.sql ...
│    │
│    ├─ detector/<base>/part_0001.json ...
│    ├─ retrieve/<base>/part_0001.json ...
│    ├─ translator_pass1/<base>/
│    │    ├─ part_0001.sql                (draft)
│    │    └─ part_0001_meta.json
│    ├─ validator/<base>/part_0001.json
│    ├─ translator_pass2/<base>/
│    │    ├─ part_0001.sql                (clean)
│    │    ├─ part_0001_doc.sql            (documented)
│    │    └─ part_0001_meta.json
│    │
│    ├─ final/
│    │    ├─ <base>_databricks.sql        (clean-only final, concatenated)
│    │    └─ <base>/
│    │         ├─ explain_summary.sql     (documented final)
│    │         └─ not_translated.sql      (all skipped blocks)
│    │
│    └─ manifests/<base>.json             (run report)
│
├─ logs/
│    ├─ main.log
│    ├─ chunk.log
│    └─ embed.log
│
└─ settings.json
```

```
src/
├─ chunk.py
├─ embed.py
├─ detector.py
├─ validator.py
├─ translator.py
├─ orchestrator.py
└─ app.py
```

# Databricks Translator Pipeline

## Module Overview

| Module | Description |
|---------|-------------|
| **chunk.py** | Phase 3 – Chunk generator (inputs: Markdown corpus; outputs: JSONL chunks). |
| **embed.py** | Phase 4 – Embeddings + retrieval (reads chunks, writes vectors, serves retrieve). |
| **detector.py** | Confirms object type + name + fast hints. |
| **validator.py** | Deterministic inter-pass signals from SQL (no LLM). |
| **translator.py** | Pass-1 draft + Pass-2 repair/normalize + summary header. |
| **orchestrator.py** | Orchestrator that wires modules in sequence for each SQL object. |

All modules are **function-based** (no classes), independently runnable from the terminal, and importable by `orchestrator.py`.  
Each module auto-creates its own log file under `project/logs/`.

---

### Folder Summary

| **Folder / File** | **Purpose** |
|--------------------|-------------|
| `scripts_input/` | Where you drop original `.sql` inputs to be translated. |
| `corpus/` | Reference documentation for retrieval (Markdown corpus + embedding outputs). |
| `output/` | Contains all intermediate and final translation artifacts for each run. |
| `output/splitter/` | Holds per-file parts: `translate/` vs `dont_translate/` + `parts.json`. |
| `output/detector/` | JSON metadata identifying object types and names (VIEW/PROC). |
| `output/retrieve/` | RAG-retrieved documentation chunks relevant to each SQL part. |
| `output/translator_pass1/` | Draft LLM translations and metadata. |
| `output/validator/` | Deterministic validation signals for fixes. |
| `output/translator_pass2/` | Final cleaned and documented SQL parts. |
| `output/final/` | Consolidated final outputs (clean `.sql`, documented `.sql`, skipped blocks). |
| `output/manifests/` | JSON summary of each run (counts, errors, etc.). |
| `logs/` | Contains logs from each processing module (main, chunk, embed). |
| `settings.json` | Global configuration (API keys, model, corpus paths). |
| `chunk.py` – `translator.py` | Independent pipeline modules for chunking, embedding, translation, etc. |
| `orchestrator.py` | Orchestrates the full multi-stage translation pipeline. |
| `app.py` | Streamlit frontend to upload `.sql`, run orchestrator, and visualize results. |

---

## Settings

**File:** `project/settings.json`

**Required keys:**
    
    {
      "api_key": "YOUR_AZURE_OPENAI_KEY",
      "azure_endpoint": "https://your-resource.openai.azure.com/",
      "embedding_deployment": "text-embedding-3-small",
      "chat_deployment": "gpt-4o",
      "target_procedure_style": "sql"
    }

`target_procedure_style` can be `"sql"` (Databricks SQL procedures with BEGIN...END) or `"python"` (Python UDFs with spark.sql()).

**Used by:**
- `embed.py` → `api_key`, `azure_endpoint`, `embedding_deployment`
- `translator.py` → `api_key`, `azure_endpoint`, `chat_deployment`, `target_procedure_style`
- `validator.py` → `target_procedure_style`

---

## Data Contracts (Shared Types)

### Part (from `split_into_objects` in `orchestrator.py`)
    
    {
      "span_index": 0,
      "text": "CREATE VIEW ...",
      "object_type": "view|procedure|unknown",
      "name": "dbo.v",
      "preamble": false
    }

### Retrieved (from `embed.retrieve`)
    
    {
      "chunks": [
        {
          "doc_id": "commands/SELECT.md",
          "page_title": "SELECT",
          "heading_path": "LIMIT",
          "chunk_id": "...",
          "score": 0.83,
          "cosine": 0.87,
          "keyword_overlap": 0.72,
          "citation": "SELECT > LIMIT"
        }
      ],
      "retrieval_weak": false,
      "stats": {"candidates": 90, "after_dedupe": 8, "threshold": 0.25}
    }

### Signals (from `validator.make_signals`)

**SQL procedure style:**
    
    {
      "object_type": "procedure",
      "errors": [{"code": "UNWANTED_DOLLARS", "msg": "..."}],
      "warnings": [{"code": "MISSING_SECURITY_INVOKER", "msg": "..."}],
      "suggestions": []
    }

**Python UDF style:**
    
    {
      "object_type": "procedure",
      "errors": [],
      "warnings": [{"code": "MISSING_DOLLARS", "msg": "..."}],
      "suggestions": []
    }

**View signals:**
    
    {
      "object_type": "view",
      "errors": [],
      "warnings": [{"code": "TOP_IN_VIEW", "msg": "Use LIMIT instead of TOP"}],
      "suggestions": [{"code": "MOVE_TO_QUALIFY", "msg": "Window filter in WHERE"}]
    }

### Translator Results

**Pass 1**
    
    {
      "draft_sql": "...",
      "citations": ["SELECT > LIMIT"],
      "todos": [],
      "notes": ["conservative", "phase4-pass1"],
      "retrieval_weak": false
    }

**Pass 2**
    
    {
      "final_sql": "...",
      "applied_fixes": ["TOP→LIMIT"],
      "remaining_todos": []
    }

---

## chunk.py — Chunk Generation

**Purpose:** Build paragraph-aware JSONL chunks from curated Markdown docs.

**Function:**
    
    build_chunks(corpus_dir: str|Path, force: bool=False) -> dict

- Scans `corpus/{commands,datatypes,scripting}/**/*.md`
- Splits by `##/###`, paragraph-aware (~600 tokens + 80 overlap)
- Writes to `corpus/chunks/*.jsonl`

**Output:** summary dict with counts, output dir.  
**Manifest:** `corpus/chunks/chunk_manifest.json` stores `mtime`, `sha1_of_body`, `total_chunks`.

**CLI**

    python src/chunk.py

---

## embed.py — Embeddings & Retrieval

**Purpose:** Build embeddings from chunks (incremental) and retrieve relevant documentation sections.

**Functions:**
    
    build_embeddings(force: bool=False, batch_size: int=64) -> dict
    retrieve(query: str, object_type: str|None=None, k_per_folder: int=6, hard_cap: int=8) -> dict

**CLI**

    python src/embed.py build
    python src/embed.py retrieve "Replace TOP with LIMIT and GETDATE in a view" view

---

## detector.py — Object Detector

**Purpose:** Confirm object type and extract name; emit quick hints.

**Function:**
    
    detect_object(sql: str) -> dict

**Example Output**
    
    {
      "object_type": "view|procedure|null",
      "name": "schema.obj|name|null",
      "hints": {
        "has_top": true,
        "has_begin": false,
        "has_dollar_quotes": false,
        "has_proc_tokens_in_view": false,
        "has_getdate": true,
        "has_over_clause": true,
        "has_qualify": false
      }
    }

**CLI**

    python src/detector.py --text "CREATE VIEW dbo.v AS SELECT TOP 10 * FROM t;"

---

## validator.py — Inter-Pass Signals (Deterministic)

**Purpose:** Produce non-LLM checks for Pass-2 guidance.

**Function:**
    
    make_signals(sql: str, object_type: str|None) -> dict

**View signals:**  
`TOP_IN_VIEW`, `PROC_TOKENS_IN_VIEW`, `MOVE_TO_QUALIFY`, `TS_CAST_AMBIGUOUS`  

**SQL procedure signals:**  
`UNWANTED_DOLLARS`, `UNWANTED_EXECUTE_AS_CALLER`, `MISSING_SECURITY_INVOKER`, `NESTED_BEGIN`, `UNSCOPED_CONTROL`

**Python UDF signals:**  
`MISSING_RETURNS`, `MISSING_DOLLARS`, `MISSING_LANGUAGE_PYTHON`, `LANGUAGE_MISMATCH`

**CLI**

    python src/validator.py --text "CREATE VIEW dbo.v AS SELECT TOP 10 * FROM t;" view

---

## translator.py — Two-Pass Translation

**Purpose:** Generate a Databricks SQL draft (Pass-1) then repair/normalize (Pass-2) using validator signals and retrieved context.

**Functions**
    
    pass1_translate(input_sql, retrieved, object_type, model=None) -> dict
    pass2_repair(draft_sql, retrieved, signals, object_type, model=None) -> dict
    prepend_summary(final_sql, citations, todos, applied_fixes) -> str
