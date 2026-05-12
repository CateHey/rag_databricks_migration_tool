# validator.py
# Phase 4: Deterministic inter-pass signals (no LLM).
# - Input: SQL text (ideally Pass-1 draft) + object_type ("view" | "procedure" | None)
# - Output: { "object_type": str|None, "errors":[], "warnings":[], "suggestions":[] }
# - Logging: creates ...\logs\validator.log if missing; minimal console.

from __future__ import annotations
import re
import sys
import json
import logging
from pathlib import Path
from typing import Dict, Any, List

# ---------- Fixed paths ----------
_PROJECT = Path(__file__).resolve().parent.parent / "project"
LOG_FILE = str(_PROJECT / "logs" / "validator.log")

# ---------- Logger ----------
def _get_logger() -> logging.Logger:
    logger = logging.getLogger("validator_phase4")
    if getattr(logger, "_configured", False):
        return logger
    logger.setLevel(logging.DEBUG)
    log_path = Path(LOG_FILE)
    log_path.parent.mkdir(parents=True, exist_ok=True)  # ensure folder
    fh = logging.FileHandler(log_path, mode="a", encoding="utf-8")
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(logging.Formatter("[%(asctime)s] %(levelname)s: %(message)s", "%Y-%m-%d %H:%M:%S"))
    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)
    ch.setFormatter(logging.Formatter("[%(levelname)s] %(message)s"))
    logger.addHandler(fh)
    logger.addHandler(ch)
    logger._configured = True  # type: ignore[attr-defined]
    logger.debug("validator logger initialized")
    return logger

# ---------- Strip comments & strings ----------
_COMMENT_BLOCK_RE = re.compile(r"/\*.*?\*/", re.DOTALL)
_COMMENT_LINE_RE  = re.compile(r"--[^\n]*")
# single-quoted strings with '' escapes
_SQ_RE            = re.compile(r"'(?:''|[^'])*'", re.DOTALL)
# dollar-quoted blocks: $$ ... $$
_DOLLAR_RE        = re.compile(r"\$\$.*?\$\$", re.DOTALL | re.IGNORECASE)

def _strip_comments(sql: str) -> str:
    s = _COMMENT_BLOCK_RE.sub(" ", sql)
    s = _COMMENT_LINE_RE.sub(" ", s)
    return s

def _mask_strings(sql: str) -> str:
    s = _SQ_RE.sub(" '' ", sql)
    # keep $$ markers presence detectable but mask content
    s = _DOLLAR_RE.sub(" $$ $$ ", s)
    return s

def _prep(sql: str) -> str:
    return _mask_strings(_strip_comments(sql))

# ---------- Helpers ----------
def _add(lst: List[Dict[str, str]], code: str, msg: str) -> None:
    lst.append({"code": code, "msg": msg})

def _has(pattern: str, s: str, flags=re.IGNORECASE) -> bool:
    return re.search(pattern, s, flags) is not None

# ---------- Settings ----------
_SETTINGS_PATH = str(_PROJECT / "settings.json")

def _load_procedure_style() -> str:
    try:
        p = Path(_SETTINGS_PATH)
        if p.exists():
            settings = json.loads(p.read_text(encoding="utf-8"))
            return settings.get("target_procedure_style", "sql")
    except Exception:
        pass
    return "sql"

# ---------- Core validation ----------
def make_signals(sql: str, object_type: str | None) -> Dict[str, Any]:
    logger = _get_logger()
    try:
        cleaned = _prep(sql)
        otype = (object_type or "").lower() or None
        procedure_style = _load_procedure_style()

        errors: List[Dict[str, str]] = []
        warnings: List[Dict[str, str]] = []
        suggestions: List[Dict[str, str]] = []

        # --------------------
        # Common detections
        # --------------------
        has_top          = _has(r"\bTOP\s+\d+\b", cleaned)
        has_begin        = _has(r"\bBEGIN\b", cleaned)
        has_end          = _has(r"\bEND\b", cleaned)
        has_over         = _has(r"\bOVER\s*\(", cleaned)
        has_qualify      = _has(r"\bQUALIFY\b", cleaned)
        has_getdate_like = _has(r"\b(GETDATE|GETUTCDATE|CURRENT_TIMESTAMP)\s*\(", cleaned)
        has_proc_tokens  = _has(r"\b(DECLARE|RETURN|RAISERROR|TRY|CATCH)\b", cleaned)
        has_dollars_as   = _has(r"\bAS\s*\$\$\b", cleaned) and _has(r"\$\$", cleaned)
        has_language_sql = _has(r"\bLANGUAGE\s+SQL\b", cleaned)
        has_language_py  = _has(r"\bLANGUAGE\s+PYTHON\b", cleaned)
        has_python_tokens = _has(r"\b(def|import|spark\.sql|except|try)\b", cleaned)
        has_sql_tokens   = _has(r"\b(SELECT|INSERT|UPDATE|DELETE|MERGE|WITH)\b", cleaned)
        has_security_inv = _has(r"\bSECURITY\s+INVOKER\b", cleaned)
        has_execute_as   = _has(r"\bEXECUTE\s+AS\s+CALLER\b", cleaned)

        # --------------------
        # VIEW checks
        # --------------------
        if otype == "view":
            if has_top:
                _add(warnings, "TOP_IN_VIEW", "Use LIMIT instead of TOP in views.")
            if has_proc_tokens:
                _add(warnings, "PROC_TOKENS_IN_VIEW", "Procedure-like tokens found in a VIEW definition; verify logic belongs in a procedure.")
            if has_over and not has_qualify:
                _add(suggestions, "MOVE_TO_QUALIFY", "Windowed expressions detected; consider filtering with QUALIFY instead of WHERE.")
            if has_getdate_like:
                _add(suggestions, "TS_CAST_AMBIGUOUS", "Timestamp function detected; cast explicitly to TIMESTAMP or DATE to avoid implicit conversions.")

        # --------------------
        # PROCEDURE checks
        # --------------------
        if otype == "procedure":
            if procedure_style == "python":
                # Python UDF checks
                if not _has(r"\bRETURNS\b\s+[A-Z_][A-Z0-9_]*", cleaned):
                    _add(errors, "MISSING_RETURNS", "Databricks Python UDF must declare RETURNS <type> (e.g., RETURNS STRING).")
                if not has_dollars_as:
                    _add(warnings, "MISSING_DOLLARS", "Python UDF body not found between $$ $$.")
                if not has_language_py:
                    _add(warnings, "MISSING_LANGUAGE_PYTHON", "Python UDF should declare LANGUAGE PYTHON.")
                if has_language_sql and has_python_tokens:
                    _add(warnings, "LANGUAGE_MISMATCH", "LANGUAGE SQL declared but body contains Python-like tokens.")
            else:
                # SQL procedure checks
                if has_dollars_as:
                    _add(errors, "UNWANTED_DOLLARS", "Databricks SQL procedures do not use $$ delimiters. Body should use BEGIN...END directly after AS.")
                if has_execute_as:
                    _add(errors, "UNWANTED_EXECUTE_AS_CALLER", "Use SQL SECURITY INVOKER instead of EXECUTE AS CALLER.")
                if not has_security_inv and not has_execute_as:
                    _add(warnings, "MISSING_SECURITY_INVOKER", "Databricks SQL procedure should declare SQL SECURITY INVOKER.")
                if has_language_py and has_sql_tokens and not has_python_tokens:
                    _add(warnings, "LANGUAGE_MISMATCH", "LANGUAGE PYTHON declared but body looks like SQL.")
                # Nested/duplicate BEGIN detection for SQL procedures
                as_match = re.search(r'\bAS\b', sql, re.IGNORECASE)
                if as_match and has_begin:
                    body = sql[as_match.end():]
                    body_clean = _strip_comments(body)
                    begin_count = len(re.findall(r"\bBEGIN\b(?!\s+TRANSACTION\b)", body_clean, re.IGNORECASE))
                    if begin_count > 1:
                        _add(errors, "NESTED_BEGIN", f"Procedure body has {begin_count} BEGIN blocks; Databricks requires exactly 1 top-level BEGIN.")

            # Common procedure checks (both styles)
            has_if     = _has(r"\bIF\b", cleaned)
            has_while  = _has(r"\bWHILE\b", cleaned)
            has_loop   = _has(r"\bLOOP\b", cleaned)
            if procedure_style == "sql" and (has_if or has_while or has_loop) and not (has_begin and has_end):
                _add(warnings, "UNSCOPED_CONTROL", "Control-flow tokens found without BEGIN...END block.")

        res = {
            "object_type": otype,
            "errors": errors,
            "warnings": warnings,
            "suggestions": suggestions
        }
        logger.info(
            "make_signals: type=%s style=%s e=%d w=%d s=%d",
            otype, procedure_style, len(errors), len(warnings), len(suggestions)
        )
        return res

    except Exception as e:
        logger.error(f"Unhandled error in make_signals: {e}")
        raise

# ---------- Minimal CLI ----------
# Usage:
#   python validator.py --text "CREATE VIEW dbo.v AS SELECT TOP 10 * FROM t;"
#   python validator.py --file "C:\path\proc.sql" procedure
if __name__ == "__main__":
    logger = _get_logger()
    try:
        if len(sys.argv) < 3:
            print(
                "Usage:\n"
                "  python validator.py --text \"<sql>\" view|procedure|unknown\n"
                "  python validator.py --file \"C:\\path\\to.sql\" view|procedure|unknown"
            )
            sys.exit(0)

        mode = sys.argv[1]
        otype = (sys.argv[3] if len(sys.argv) > 3 else None)
        if mode == "--text":
            sql_text = sys.argv[2]
        elif mode == "--file":
            p = Path(sys.argv[2])
            sql_text = p.read_text(encoding="utf-8", errors="ignore")
        else:
            print("First arg must be --text or --file")
            sys.exit(1)

        result = make_signals(sql_text, otype)
        print(json.dumps(result, indent=2))
    except Exception as ex:
        logger.error(f"Fatal error in CLI: {ex}")
        raise
