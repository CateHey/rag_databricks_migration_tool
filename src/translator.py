# translator.py
# Phase 4: Two-pass translation (function-based, no classes).
# - pass1_translate: produce a conservative Databricks SQL draft grounded by retrieved chunks
# - pass2_repair: apply deterministic fixes + (optionally) LLM repair using validator signals
# - prepend_summary: add a top comment with citations, TODOs, and applied fixes
#
# Logging: creates project/logs/translator.log if missing.

from __future__ import annotations
import json
import os
import re
import logging
from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional

# -------- Fixed paths --------
_PROJECT = Path(__file__).resolve().parent.parent / "project"
LOG_FILE = str(_PROJECT / "logs" / "translator.log")
SETTINGS_PATH = str(_PROJECT / "settings.json")

# -------- Logger --------
def _get_logger() -> logging.Logger:
    logger = logging.getLogger("translator_phase4")
    if getattr(logger, "_configured", False):
        return logger
    logger.setLevel(logging.DEBUG)
    log_path = Path(LOG_FILE)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    fh = logging.FileHandler(log_path, mode="a", encoding="utf-8")
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(logging.Formatter("[%(asctime)s] %(levelname)s: %(message)s", "%Y-%m-%d %H:%M:%S"))
    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)
    ch.setFormatter(logging.Formatter("[%(levelname)s] %(message)s"))
    logger.addHandler(fh)
    logger.addHandler(ch)
    logger._configured = True  # type: ignore[attr-defined]
    logger.debug("translator logger initialized")
    return logger

# -------- Settings / Azure client --------
def _load_settings(path: str = SETTINGS_PATH) -> dict:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"settings.json not found at {p}")
    settings = json.loads(p.read_text(encoding="utf-8"))
    if not settings.get("api_key"):
        settings["api_key"] = os.environ.get("AZURE_API_KEY", "")
    if not settings.get("azure_endpoint"):
        settings["azure_endpoint"] = os.environ.get("AZURE_ENDPOINT", "")
    return settings

def _get_azure_client():
    # Lazy import to keep module importable without the package
    from openai import AzureOpenAI
    settings = _load_settings()
    client = AzureOpenAI(
        api_key=settings["api_key"],
        api_version="2024-12-01-preview",
        azure_endpoint=settings["azure_endpoint"],
    )
    return client, settings

# -------- Small helpers --------
def _extract_citations(retrieved: Dict[str, Any], cap: int = 8) -> List[str]:
    items = retrieved.get("chunks", []) or []
    cites = []
    for ch in items[:cap]:
        c = ch.get("citation")
        if c and c not in cites:
            cites.append(c)
    return cites

_TODO_RE = re.compile(r"(?im)^\s*--\s*TODO:.*$")

def _scan_todos(sql: str) -> List[str]:
    return [m.group(0).strip() for m in _TODO_RE.finditer(sql)]

def _strip_trailing_semicolons(sql: str) -> str:
    return re.sub(r"[ \t]*;[ \t]*$", "", sql.strip())

def _ensure_ends_with_semicolon(sql: str) -> str:
    s = sql.rstrip()
    return s if s.endswith(";") else s + ";"

# A conservative TOP->LIMIT transform for SELECT statements.
# Notes:
# - Only transforms patterns like: SELECT TOP 10 ... FROM ...
# - If a LIMIT already exists, do nothing.
# - Appends LIMIT at the end of the outer-most query (naive but safe-ish for views).
_TOP_RE = re.compile(r"(?is)^\s*SELECT\s+TOP\s+(\d+)\s+", re.IGNORECASE)

def _apply_safe_fixes(sql: str, object_type: Optional[str], applied: List[str]) -> str:
    s = sql
    # Avoid double-limiting
    if re.search(r"(?i)\bLIMIT\s+\d+\b", s):
        pass
    else:
        m = _TOP_RE.search(s)
        if m and (object_type == "view" or object_type is None):
            n = m.group(1)
            # remove TOP N token
            s = _TOP_RE.sub("SELECT ", s, count=1)
            # append LIMIT N to the outer statement
            s = _strip_trailing_semicolons(s)
            s = s + f"\nLIMIT {n};"
            applied.append("TOP→LIMIT")
    return s

def _llm_chat(messages: List[Dict[str, str]], model: Optional[str]) -> str:
    logger = _get_logger()
    if not model:
        # Try settings.json
        try:
            _, settings = _get_azure_client()
            model = settings.get("chat_deployment")
        except Exception as e:
            logger.warning(f"LLM disabled: {e}")
            return ""
    try:
        client, settings = _get_azure_client()
        deployment = model or settings.get("chat_deployment")
        if not deployment:
            return ""
        resp = client.chat.completions.create(
            model=deployment,
            messages=messages,
            temperature=0.1,
            max_tokens=2000,
        )
        return (resp.choices[0].message.content or "").strip()
    except Exception as e:
        logger.error(f"LLM call failed: {e}")
        return ""

def _normalize_object_type(object_type: Optional[str]) -> str:
    if not object_type:
        return "unknown"
    t = object_type.strip().lower()
    if t in {"view", "procedure"}:
        return t
    # por si viene "proc" del detector
    if t in {"proc", "procedure_sql"}:
        return "procedure"
    return "unknown"


def _get_procedure_style() -> str:
    try:
        settings = _load_settings()
        return settings.get("target_procedure_style", "sql")
    except Exception:
        return "sql"


def _build_pass1_system_prompt(object_type: Optional[str], procedure_style: str = "sql") -> str:
    otype = _normalize_object_type(object_type)

    header = (
        "You translate SQL Server (T-SQL) to Databricks SQL (Unity Catalog).\n"
        "OUTPUT CONTRACT (must follow exactly):\n"
        "- Return a SINGLE executable Databricks SQL script. No explanations. No markdown fences.\n"
    )

    view_rules = (
        "VIEW RULES:\n"
        "- Output MUST start with: CREATE OR REPLACE VIEW <schema>.<name>\n"
        "- Then the keyword AS on its own line, then a SELECT body, then a single semicolon.\n"
        "- Never return a bare SELECT.\n"
        "- Do NOT use COPY GRANTS (Snowflake-only).\n"
        "- Prefer unquoted identifiers unless quoted/mixed-case exists in the source; preserve explicit schema qualifiers in FROM/JOIN.\n"
        "- Keep semantics exactly (columns, filters, windowing). Use QUALIFY when strictly required (e.g., to deduplicate ties with ROW_NUMBER).\n"
        "- Use CAST(expr AS type) instead of :: for type casting.\n"
        "- Use COALESCE instead of ISNULL.\n"
        "\n"
    )

    procedure_rules_sql = """
    PROCEDURE RULES (Databricks SQL — strict, safe, non-inventive):

    GENERAL STRUCTURE
    - Output MUST start with:
        CREATE OR REPLACE PROCEDURE <schema>.<name>(<args>)
    - PARAMETERS:
        • Remove all @ prefixes.
        • Convert SQL Server types to Databricks types:
            NVARCHAR, VARCHAR, TEXT → STRING
            INT → INT
            BIGINT → BIGINT
            SMALLINT → SMALLINT
            TINYINT → TINYINT
            MONEY, SMALLMONEY → DECIMAL(19,4)
            BIT or flag types → BOOLEAN
            DATETIME/DATETIME2 → TIMESTAMP
            FLOAT, REAL → DOUBLE
            DECIMAL(p,s), NUMERIC(p,s) → DECIMAL(p,s)
        • If parameter name collides with a column, prefix with p_.
    - IDENTIFIERS:
        • Remove all [brackets].
        • Always output schema.object, never [schema].[object].
    - PARAMETER SHADOWING (CRITICAL RULE):
    • If a parameter name is identical to any column referenced in the procedure (e.g., BusinessEntityID, Rate, HireDate), the parameter MUST be renamed automatically to p_<name>.
    • After renaming, ALL references to that parameter inside the procedure body MUST use the prefixed name (p_<name>).
    • NEVER allow expressions like: column = column. This is always invalid. Convert to: column = p_column.
    • When in doubt, always prefix parameters with p_ to avoid accidental shadowing.

    HEADER ORDER (REQUIRED)
    After the signature, output these lines, each on its own line and in this order:
        LANGUAGE SQL
        SQL SECURITY INVOKER
        AS

    BODY RULES (MUST FOLLOW EXACTLY)
    - NO $$ delimiters. The body starts directly after AS.
    - The body MUST be a single BEGIN ... END; block.
    - Inside BEGIN...END there MUST be:
        1) Optional DECLARE section at the start of the BEGIN block.
        2) Executable statements.
        3) Optional EXCEPTION block before END.
    - BEGIN block rules:
        • Only one BEGIN and one END.
        • No nested BEGIN/END blocks.
        • Must contain at least one RETURN.
    - EXCEPTION block rules:
        • EXCEPTION WHEN OTHER THEN RETURN 'Error occurred';
        • NO CALL statements unless the original procedure explicitly called an object with that exact name.
        • NEVER invent log procedures, tables, or functions.
        • ONLY allowed action in EXCEPTION is: RETURN '<error message>';
    - Logic rules:
        • Preserve UPDATE/INSERT/SELECT semantics.
        • Remove all SQL Server-specific syntax.
        • Do NOT rewrite or add extra logic not present in the original T-SQL.

    STRICT PROHIBITIONS
    - NEVER output:
        • SQL Server CREATE PROCEDURE syntax.
        • @variables or @assignments.
        • SET NOCOUNT ON.
        • TRY/CATCH blocks (convert them).
        • BEGIN TRY, END TRY, BEGIN CATCH, END CATCH.
        • BEGIN TRAN, COMMIT, ROLLBACK, @@TRANCOUNT.
        • $$ delimiters (those are for Snowflake/Python, NOT Databricks SQL).
        • RETURNS <type> in the procedure header (Databricks SQL procedures do not declare a return type).
        • EXECUTE AS CALLER (use SQL SECURITY INVOKER instead).
        • ::STRING or any :: casting (use CAST() instead).
        • Any invented CALL, procedure, function or table.
        • Any invented logging mechanism.

    EXCEPTION TRANSLATION RULE
    - Convert T-SQL TRY/CATCH to:
        EXCEPTION WHEN OTHER THEN RETURN 'Error occurred';
    - Do not include any additional logic unless the original code had it AND the referenced object exists in the input.

    CONCRETE EXAMPLE — TRY/CATCH to BEGIN/EXCEPTION (MUST follow this pattern):

    Input (SQL Server):
      CREATE PROCEDURE [HumanResources].[uspExample]
          @ID [int], @Name [nvarchar](50)
      AS
      BEGIN
          SET NOCOUNT ON;
          BEGIN TRY
              BEGIN TRANSACTION;
              UPDATE HumanResources.Employee SET Name = @Name WHERE ID = @ID;
              COMMIT TRANSACTION;
          END TRY
          BEGIN CATCH
              IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
              EXECUTE [dbo].[uspLogError];
          END CATCH;
      END;

    Output (Databricks SQL — CORRECT):
      CREATE OR REPLACE PROCEDURE HumanResources.uspExample(
          p_ID INT,
          p_Name STRING
      )
      LANGUAGE SQL
      SQL SECURITY INVOKER
      AS
      BEGIN
          UPDATE HumanResources.Employee SET Name = p_Name WHERE ID = p_ID;
          RETURN 'OK';
      EXCEPTION
          WHEN OTHER THEN RETURN 'Error occurred';
      END;

    KEY POINTS FROM THIS EXAMPLE:
    - NO $$ delimiters. Body starts directly after AS.
    - NO RETURNS in the header.
    - LANGUAGE SQL and SQL SECURITY INVOKER in the header.
    - The outer BEGIN, BEGIN TRY, BEGIN CATCH all collapse into ONE single BEGIN.
    - EXCEPTION replaces the entire CATCH block.
    - No nested BEGIN blocks. No BEGIN TRANSACTION. No COMMIT/ROLLBACK.
    - Only ONE BEGIN and ONE matching END in the entire body.
    - Use plain string literals, not ::STRING casting.

    RETURN RULE
    - If the original procedure did not return a scalar value:
        RETURN 'OK';

    VALIDITY REQUIREMENT
    - The generated output MUST be valid Databricks SQL syntax.
    - If uncertain, simplify — do NOT invent objects or logic.
    - Safety over completeness: omit features rather than generate invalid or imaginary ones.
    """

    procedure_rules_python = """
    PYTHON UDF RULES (Databricks Python — strict, safe):

    GENERAL STRUCTURE
    - Output MUST start with:
        CREATE OR REPLACE FUNCTION <schema>.<name>(<args>)
    - Use CREATE FUNCTION, NOT CREATE PROCEDURE.
    - PARAMETERS:
        • Remove all @ prefixes.
        • Convert SQL Server types to Databricks types (same mapping as SQL procedures).
        • If parameter name collides with a column, prefix with p_.
    - IDENTIFIERS:
        • Remove all [brackets].
        • Always output schema.object, never [schema].[object].

    HEADER ORDER (REQUIRED)
        RETURNS STRING
        LANGUAGE PYTHON
        AS

    BODY RULES
    - Wrap the body with: $$ ... $$
    - Inside: write valid Python 3 code.
    - Use spark.sql("...") for any SQL operations (UPDATE, INSERT, DELETE, SELECT).
    - Use f-strings for parameter interpolation into SQL.
    - Use try/except for error handling (replaces T-SQL TRY/CATCH).
    - Must end with: return 'OK' (or appropriate return value).

    STRICT PROHIBITIONS
    - NEVER output SQL Server syntax inside the Python body.
    - NEVER use @variables.
    - NEVER invent tables, functions, or procedures.

    CONCRETE EXAMPLE:

    Input (SQL Server):
      CREATE PROCEDURE [HumanResources].[uspExample]
          @ID [int], @Name [nvarchar](50)
      AS
      BEGIN
          SET NOCOUNT ON;
          BEGIN TRY
              UPDATE HumanResources.Employee SET Name = @Name WHERE ID = @ID;
          END TRY
          BEGIN CATCH
              EXECUTE [dbo].[uspLogError];
          END CATCH;
      END;

    Output (Databricks Python — CORRECT):
      CREATE OR REPLACE FUNCTION HumanResources.uspExample(
          p_ID INT,
          p_Name STRING
      )
      RETURNS STRING
      LANGUAGE PYTHON
      AS $$
      try:
          spark.sql(f"UPDATE HumanResources.Employee SET Name = '{p_Name}' WHERE ID = {p_ID}")
          return 'OK'
      except Exception as e:
          return f'Error: {str(e)}'
      $$;

    VALIDITY REQUIREMENT
    - The generated output MUST be valid Databricks Python UDF syntax.
    - If uncertain, simplify — do NOT invent objects or logic.
    """

    general_rules = (
        "GENERAL RULES:\n"
        "1) Output Databricks SQL only.\n"
        "2) Prefer ANSI joins and Databricks-native functions; if uncertain, add a line starting with '-- TODO:' stating the uncertainty.\n"
        "3) Do not invent objects/columns. Keep ordering/semantics.\n"
        "4) If CREATE name/sig cannot be inferred, emit a valid placeholder (e.g., <schema>.<name>) and add a '-- TODO:' line, but still emit full DDL (no bare SELECT).\n"
        "5) Terminate statements properly (view ends with ';', SQL procedure ends with 'END;', Python UDF ends with '$$;').\n"
    )

    proc_rules = procedure_rules_python if procedure_style == "python" else procedure_rules_sql

    if otype == "view":
        return header + view_rules + general_rules
    elif otype == "procedure":
        return header + proc_rules + general_rules
    else:
        return header + view_rules + proc_rules + general_rules


def _build_pass2_system_prompt(object_type: Optional[str], procedure_style: str = "sql") -> str:
    otype = _normalize_object_type(object_type)

    header = (
        "You are a careful Databricks SQL fixer. Normalize/repair the input into ONE executable Databricks SQL script if needed; if not, just return the same input.\n"
        "No explanations. No markdown fences.\n\n"
    )

    generic_requirements = (
        "SAFE FIXES (applies to all objects):\n"
        "- Apply validator suggestions when unambiguous (e.g., TOP→LIMIT, use QUALIFY for tie-breaking if needed, bracket→identifier, function equivalences).\n"
        "- Preserve semantics and explicit schema qualification; do not invent columns/tables.\n"
        "- If anything remains uncertain, keep original and add '-- TODO:' explaining the ambiguity.\n"
        "- Ensure final output compiles in Databricks SQL as-is.\n"
    )

    view_requirements = (
        "HARD REQUIREMENTS FOR VIEWS:\n"
        "- Script MUST begin with 'CREATE OR REPLACE VIEW ' followed by <schema>.<name>.\n"
        "- Do NOT use COPY GRANTS (Snowflake-only).\n"
        "- Then 'AS' on a new line, then the SELECT body, then a single semicolon at the end.\n"
        "- If the input is a bare SELECT, wrap it accordingly.\n"
        "- Use CAST(expr AS type) instead of :: casting.\n"
        "- Use COALESCE instead of ISNULL.\n"
        "\n"
    )

    procedure_requirements_sql = (
        "HARD REQUIREMENTS FOR SQL PROCEDURES:\n"
        "- Must start with CREATE OR REPLACE PROCEDURE.\n"
        "- Header must have LANGUAGE SQL and SQL SECURITY INVOKER (not EXECUTE AS CALLER).\n"
        "- NO RETURNS in the procedure header.\n"
        "- NO $$ delimiters. Body starts directly after AS with BEGIN...END.\n"
        "- Only one BEGIN and one END. No nested BEGIN/END blocks.\n"
        "- Use EXCEPTION WHEN OTHER THEN for error handling.\n"
        "- Use DECIMAL(19,4) for MONEY types (not NUMBER).\n"
        "- Use BIGINT, SMALLINT, TINYINT directly (not NUMBER(38,0) etc.).\n"
        "- No ::STRING casting. Use plain string literals.\n"
        "\n"
    )

    procedure_requirements_python = (
        "HARD REQUIREMENTS FOR PYTHON UDFs:\n"
        "- Must start with CREATE OR REPLACE FUNCTION (not PROCEDURE).\n"
        "- Header must have RETURNS STRING and LANGUAGE PYTHON.\n"
        "- Body wrapped in $$ ... $$.\n"
        "- Python code inside, using spark.sql() for SQL operations.\n"
        "- Use try/except for error handling.\n"
        "\n"
    )

    proc_req = procedure_requirements_python if procedure_style == "python" else procedure_requirements_sql

    if otype == "view":
        return header + view_requirements + generic_requirements
    elif otype == "procedure":
        return header + proc_req + generic_requirements
    else:
        hybrid = (
            "Object type is uncertain (could be VIEW or PROCEDURE).\n"
            "If the input already clearly looks like a VIEW, normalize it as a VIEW.\n"
            "If it looks like a PROCEDURE, normalize it as a PROCEDURE.\n"
            "If still ambiguous, prefer VIEW and add '-- TODO:' clarifying the assumption.\n\n"
        )
        return header + hybrid + view_requirements + proc_req + generic_requirements


# -------- Public API --------
def pass1_translate(input_sql: str,
                    retrieved: Dict[str, Any],
                    object_type: Optional[str],
                    model: Optional[str] = None) -> Dict[str, Any]:
    """
    -> {"draft_sql": "...", "citations": [...], "todos": [...], "notes": [...], "retrieval_weak": bool}
    """
    logger = _get_logger()
    citations = _extract_citations(retrieved)
    retrieval_weak = bool(retrieved.get("retrieval_weak", False))
    procedure_style = _get_procedure_style()

    system_prompt = _build_pass1_system_prompt(object_type, procedure_style)

    ctx_sections = "\n".join(f"- {c}" for c in citations) if citations else "- (no relevant sections)"

    user_prompt = f"""Source object type: {object_type or 'unknown'}.

Use these Databricks doc sections as your grounding (titles):
{ctx_sections}

Now translate the following to **Databricks SQL only**. If unsure: add `-- TODO:` lines.

---BEGIN SOURCE---
{input_sql}
---END SOURCE---"""

    # Try LLM; fall back to echo with TODO if unavailable
    draft_sql = _llm_chat(
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        model=model,
    )
    if not draft_sql:
        draft_sql = f"""-- TODO: Model unavailable; conservative pass-through. Review manually.
{input_sql}"""

    todos = _scan_todos(draft_sql)
    notes = ["conservative", "phase4-pass1"]
    logger.info(f"pass1_translate: citations={len(citations)} weak={retrieval_weak} todos={len(todos)}")
    return {
        "draft_sql": draft_sql.strip(),
        "citations": citations,
        "todos": todos,
        "notes": notes,
        "retrieval_weak": retrieval_weak,
    }

def pass2_repair(draft_sql: str,
                 retrieved: Dict[str, Any],
                 signals: Dict[str, Any],
                 object_type: Optional[str],
                 model: Optional[str] = None) -> Dict[str, Any]:
    """
    -> {"final_sql": "...", "applied_fixes": [...], "remaining_todos": [...]}
    """
    logger = _get_logger()
    applied_fixes: List[str] = []

    # 1) Apply small deterministic fixes (very conservative)
    repaired = _apply_safe_fixes(draft_sql, object_type, applied_fixes)

    # 2) If an LLM is available, ask it to normalize/repair using validator signals + retrieved citations
    sig_errors = signals.get("errors", [])
    sig_warnings = signals.get("warnings", [])
    sig_suggestions = signals.get("suggestions", [])
    citations = _extract_citations(retrieved)

    procedure_style = _get_procedure_style()
    require_llm = bool(sig_errors or sig_warnings or sig_suggestions)
    if require_llm:
        system_prompt = _build_pass2_system_prompt(object_type, procedure_style)
        guide = {
            "object_type": object_type,
            "procedure_style": procedure_style,
            "validator": {
                "errors": sig_errors,
                "warnings": sig_warnings,
                "suggestions": sig_suggestions,
            },
            "citations": citations,
        }
        user_prompt = f"""Repair and normalize this draft for Databricks:

Guidance (JSON):
{json.dumps(guide, indent=2)}

---BEGIN DRAFT---
{repaired}
---END DRAFT---

Output Databricks SQL only. If unsure about any fix, add `-- TODO:` and leave the original structure."""
        llm_out = _llm_chat(
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            model=model,
        )
        if llm_out:
            repaired = llm_out

    # 3) Post-process formatting hygiene
    repaired = repaired.strip()
    # Ensure one terminal semicolon for single statements (best-effort; safe for views)
    if object_type == "view":
        repaired = _ensure_ends_with_semicolon(_strip_trailing_semicolons(repaired))

    remaining_todos = _scan_todos(repaired)
    logger.info(f"pass2_repair: fixes={applied_fixes} todos_left={len(remaining_todos)}")
    return {
        "final_sql": repaired,
        "applied_fixes": applied_fixes,
        "remaining_todos": remaining_todos,
    }

def prepend_summary(final_sql: str,
                    citations: List[str],
                    todos: List[str],
                    applied_fixes: List[str]) -> str:
    """
    -> "<comment block>\\n<final databricks sql>"
    """
    lines: List[str] = []
    lines.append("-- ===============================================")
    lines.append("-- Translation summary (SQL Server to Databricks)")
    if citations:
        lines.append("-- Citations:")
        for c in citations:
            lines.append(f"--   - {c}")
    else:
        lines.append("-- Citations: (none)")
    if applied_fixes:
        lines.append("-- Applied fixes:")
        for f in applied_fixes:
            lines.append(f"--   - {f}")
    else:
        lines.append("-- Applied fixes: (none)")
    if todos:
        lines.append("-- TODOs:")
        for t in todos:
            lines.append(f"--   {t}")
    else:
        lines.append("-- TODOs: (none)")
    lines.append("-- ===============================================")
    summary = "\n".join(lines)
    return f"{summary}\n{final_sql.strip()}"
