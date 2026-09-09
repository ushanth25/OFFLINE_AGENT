import sqlite3
import json
from datetime import datetime
from typing import Dict, Any, Optional, List
from backend.config import AUDIT_DB_PATH

class AuditService:
    @classmethod
    def init_db(cls):
        AUDIT_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(AUDIT_DB_PATH) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS audit_logs (
                    task_id TEXT PRIMARY KEY,
                    timestamp TEXT,
                    user_request TEXT,
                    uploaded_files TEXT,
                    selected_agent TEXT,
                    selected_model TEXT,
                    routing_reason TEXT,
                    execution_steps TEXT,
                    rag_sources TEXT,
                    tools_called TEXT,
                    generated_files TEXT,
                    verification_result TEXT,
                    errors TEXT
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS error_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id TEXT,
                    timestamp TEXT,
                    component TEXT,
                    error_type TEXT,
                    error_message TEXT,
                    stack_trace TEXT,
                    remediation TEXT,
                    status TEXT DEFAULT 'RECORDED'
                )
            """)
            conn.commit()

    @classmethod
    def log_error(cls, task_id: str, component: str, error_type: str, error_message: str, stack_trace: str = "", remediation: str = ""):
        cls.init_db()
        try:
            with sqlite3.connect(AUDIT_DB_PATH) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO error_logs (
                        task_id, timestamp, component, error_type, error_message, stack_trace, remediation
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    task_id,
                    datetime.now().isoformat(),
                    component,
                    error_type,
                    error_message,
                    stack_trace,
                    remediation
                ))
                conn.commit()
        except Exception:
            pass

    @classmethod
    def get_error_logs(cls, limit: int = 50) -> List[Dict[str, Any]]:
        cls.init_db()
        with sqlite3.connect(AUDIT_DB_PATH) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM error_logs ORDER BY id DESC LIMIT ?", (limit,))
            rows = cursor.fetchall()
            return [dict(r) for r in rows]

    @classmethod
    def save_task_log(cls, data: Dict[str, Any]):
        cls.init_db()
        with sqlite3.connect(AUDIT_DB_PATH) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO audit_logs (
                    task_id, timestamp, user_request, uploaded_files, selected_agent,
                    selected_model, routing_reason, execution_steps, rag_sources,
                    tools_called, generated_files, verification_result, errors
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                data.get("task_id"),
                data.get("timestamp", datetime.now().isoformat()),
                data.get("user_request", ""),
                json.dumps(data.get("uploaded_files", [])),
                data.get("selected_agent", ""),
                data.get("selected_model", ""),
                data.get("routing_reason", ""),
                json.dumps(data.get("execution_steps", [])),
                json.dumps(data.get("rag_sources", [])),
                json.dumps(data.get("tools_called", [])),
                json.dumps(data.get("generated_files", [])),
                json.dumps(data.get("verification_result", {})),
                json.dumps(data.get("errors", []))
            ))
            conn.commit()

    @classmethod
    def get_task_log(cls, task_id: str) -> Optional[Dict[str, Any]]:
        cls.init_db()
        with sqlite3.connect(AUDIT_DB_PATH) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM audit_logs WHERE task_id = ?", (task_id,))
            row = cursor.fetchone()
            if not row:
                return None
            return {
                "task_id": row["task_id"],
                "timestamp": row["timestamp"],
                "user_request": row["user_request"],
                "uploaded_files": json.loads(row["uploaded_files"] or "[]"),
                "selected_agent": row["selected_agent"],
                "selected_model": row["selected_model"],
                "routing_reason": row["routing_reason"],
                "execution_steps": json.loads(row["execution_steps"] or "[]"),
                "rag_sources": json.loads(row["rag_sources"] or "[]"),
                "tools_called": json.loads(row["tools_called"] or "[]"),
                "generated_files": json.loads(row["generated_files"] or "[]"),
                "verification_result": json.loads(row["verification_result"] or "{}"),
                "errors": json.loads(row["errors"] or "[]")
            }

    @classmethod
    def list_all_logs(cls) -> List[Dict[str, Any]]:
        cls.init_db()
        with sqlite3.connect(AUDIT_DB_PATH) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT task_id, timestamp, user_request, selected_agent, selected_model FROM audit_logs ORDER BY timestamp DESC")
            rows = cursor.fetchall()
            return [dict(r) for r in rows]

