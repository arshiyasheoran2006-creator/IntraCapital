import re
import json
import logging
from typing import Dict, Any, List, Tuple

logger = logging.getLogger("watchtower.log_parser")

class LogParserKit:
    """
    IBM Data Prep Kit & Docling style structural log parsing & feature prep module.
    Normalizes web action logs, extracts heuristic threat patterns (SQLi, XSS, Path Traversal),
    calculates user action velocity, and prepares structured text prompts for IBM Granite reasoning.
    """

    SQL_INJECTION_PATTERNS = [
        r"(\%27)|(\')|(\-\-)|(\%23)|(#)",
        r"((\%3D)|(=))[^\n]*((%27)|(\')|(\-\-)|(\%3B)|(;))",
        r"\b(UNION|SELECT|INSERT|UPDATE|DELETE|DROP|ALTER|EXEC|OR|AND)\b",
        r"\'\s*or\s*\'?\d+\'?\s*=\s*\'?\d+",
        r"1=1|1\s*=\s*1"
    ]

    XSS_PATTERNS = [
        r"<script[^>]*>",
        r"javascript:",
        r"onload\s*=",
        r"onerror\s*=",
        r"eval\(",
        r"document\.cookie"
    ]

    PATH_TRAVERSAL_PATTERNS = [
        r"\.\./\.\.",
        r"/etc/passwd",
        r"/win\.ini",
        r"cmd\.exe",
        r"/bin/sh"
    ]

    @classmethod
    def sanitize_and_normalize(cls, event_data: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize log entries for standard schema downstream consumption."""
        user_id = str(event_data.get("user_id", "anonymous")).strip()
        action_type = str(event_data.get("action_type", "unknown")).lower().strip()
        element = str(event_data.get("element", "")).strip()
        metadata = event_data.get("metadata", {}) or {}

        # Ensure metadata is a dictionary
        if isinstance(metadata, str):
            try:
                metadata = json.loads(metadata)
            except Exception:
                metadata = {"raw_payload": metadata}

        return {
            "user_id": user_id,
            "action_type": action_type,
            "element": element,
            "metadata": metadata
        }

    @classmethod
    def inspect_threat_payloads(cls, element: str, metadata: Dict[str, Any]) -> List[str]:
        """Extract explicit vulnerability threat indicators from user inputs."""
        findings = []

        combined_text = f"{element} {json.dumps(metadata)}"

        # 1. SQL Injection Check
        for pattern in cls.SQL_INJECTION_PATTERNS:
            if re.search(pattern, combined_text, re.IGNORECASE):
                findings.append("SQL Injection pattern detected in input payload")
                break

        # 2. XSS Check
        for pattern in cls.XSS_PATTERNS:
            if re.search(pattern, combined_text, re.IGNORECASE):
                findings.append("Cross-Site Scripting (XSS) snippet detected in input payload")
                break

        # 3. Path Traversal
        for pattern in cls.PATH_TRAVERSAL_PATTERNS:
            if re.search(pattern, combined_text, re.IGNORECASE):
                findings.append("Directory/Path Traversal string detected")
                break

        # 4. Sensitive Admin Endpoint Scan
        sensitive_paths = ["/admin", "/config", "/env", "/api/v1/export-all", "/backup", "/db", "sudo"]
        for p in sensitive_paths:
            if p in combined_text.lower():
                findings.append(f"Attempted access to privileged resource path ({p})")
                break

        # 5. Failed Attempt Velocity / Brute Force
        failed_count = metadata.get("failed_attempts", 0) or metadata.get("attempt_count", 0)
        if isinstance(failed_count, (int, float)) and failed_count >= 3:
            findings.append(f"Multiple consecutive failed actions detected ({int(failed_count)} attempts)")

        # 6. Click-bot / High Frequency Action
        rapid_clicks = metadata.get("click_rate_per_sec", 0) or metadata.get("rapid_click_count", 0)
        if isinstance(rapid_clicks, (int, float)) and rapid_clicks >= 5:
            findings.append(f"Abnormally high action rate ({rapid_clicks} actions/sec) indicating automated script")

        return findings

    @classmethod
    def build_docling_log_doc(cls, current_event: Dict[str, Any], historical_context: List[Dict[str, Any]], threat_findings: List[str]) -> str:
        """Formulate a structured Document layout (Docling style) for Granite LLM contextual analysis."""
        lines = []
        lines.append("=== INTRACAPITAL WATCHTOWER ACTIVITY LOG DOCUMENT ===")
        lines.append(f"Target User ID: {current_event.get('user_id')}")
        lines.append(f"Action Type: {current_event.get('action_type')}")
        lines.append(f"Target Element / Route: {current_event.get('element')}")
        lines.append(f"Timestamp: {current_event.get('timestamp')}")
        lines.append(f"Event Metadata: {json.dumps(current_event.get('metadata', {}))}")
        lines.append("")

        lines.append("--- HEURISTIC RISK SCAN FINDINGS ---")
        if threat_findings:
            for f in threat_findings:
                lines.append(f" - [THREAT SIGNAL] {f}")
        else:
            lines.append(" - No explicit signature threats found in payload syntax.")
        lines.append("")

        lines.append("--- RECENT HISTORICAL PATTERNS (CHROMADB VECTOR SEARCH) ---")
        if historical_context:
            for i, ctx in enumerate(historical_context, 1):
                doc_str = ctx.get("document", "")
                dist = ctx.get("distance", 0.0)
                lines.append(f" Match #{i} (Similarity Distance: {dist:.3f}): {doc_str}")
        else:
            lines.append(" - No prior vector history found for this user/pattern.")

        lines.append("======================================================")
        return "\n".join(lines)
