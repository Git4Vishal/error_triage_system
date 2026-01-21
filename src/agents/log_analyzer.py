"""Log Analyzer Agent - Diagnoses errors from logs for any GCP service"""
import logging
import re
from typing import Dict

from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI

from ..graph.state import ErrorTriageState

logger = logging.getLogger(__name__)


class LogAnalyzerAgent:
    """
    Analyzes error logs from any GCP service to identify root cause.

    Uses pattern matching + LLM for intelligent error categorization.
    Supports: Cloud Run, Cloud Functions, GKE, Vertex AI, and more.
    """

    ERROR_PATTERNS = {
        "resource_exhaustion": [
            r"memory.*exceeded",
            r"OOM killer",
            r"OOMKilled",
            r"disk.*full",
            r"quota.*exceeded",
            r"ResourceExhausted",
            r"out of memory",
            r"container.*memory limit"
        ],
        "dependency_error": [
            r"ModuleNotFoundError",
            r"ImportError",
            r"No module named",
            r"package.*not found",
            r"version.*conflict",
            r"cannot import",
            r"dependency.*failed"
        ],
        "data_error": [
            r"file not found",
            r"DataFrame.*null",
            r"schema.*mismatch",
            r"ValueError.*column",
            r"KeyError",
            r"invalid.*format",
            r"parsing.*error"
        ],
        "timeout": [
            r"timeout",
            r"exceeded.*time limit",
            r"TimeoutError",
            r"deadline exceeded",
            r"timed out",
            r"request timeout"
        ],
        "permission_error": [
            r"PermissionDenied",
            r"403 Forbidden",
            r"IAM.*permission",
            r"Access denied",
            r"Insufficient.*permission",
            r"authorization.*failed",
            r"forbidden"
        ],
        "configuration_error": [
            r"configuration.*invalid",
            r"config.*error",
            r"invalid.*environment",
            r"missing.*variable",
            r"port.*bind",
            r"address already in use"
        ],
        "network_error": [
            r"connection.*refused",
            r"network.*unreachable",
            r"DNS.*failed",
            r"certificate.*verify",
            r"SSL.*error",
            r"connection.*timeout"
        ]
    }

    def __init__(self, llm: ChatGoogleGenerativeAI):
        self.llm = llm
        self._setup_prompts()

    def _setup_prompts(self):
        """Setup LLM prompts for error analysis"""

        self.analysis_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an expert SRE diagnosing GCP service failures. Analyze the error logs and provide:

1. Root Cause: Identify the primary reason for failure
2. Confidence: How confident are you in this diagnosis (0-1)
3. Key Evidence: Specific log lines that support your diagnosis
4. Service Context: Consider the GCP service type in your analysis

Be concise and technical. Focus on actionable insights."""),
            ("human", """Service: {service_name}
Resource Type: {resource_type}
Error Type: {error_type}
Error Logs:
{error_logs}

Provide diagnosis in this JSON format:
{{
    "root_cause": "brief description",
    "confidence": 0.95,
    "key_evidence": ["log line 1", "log line 2"],
    "technical_details": "deeper technical explanation",
    "service_specific_context": "context specific to this GCP service"
}}""")
        ])

    def _pattern_match_category(self, error_message: str) -> str:
        """Fast pattern matching for common error types"""

        error_lower = error_message.lower()

        for category, patterns in self.ERROR_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, error_lower, re.IGNORECASE):
                    return category

        return "unknown"

    def analyze(self, state: ErrorTriageState) -> Dict:
        """
        Analyze error logs and identify root cause.

        Returns:
            Dict with error_type, error_category, root_cause
        """

        logger.info(f"Analyzing logs for {state['service_name']} resource {state['resource_id']}")

        # Fetch logs (using tool)
        from ..tools.log_fetcher import fetch_logs
        error_logs = fetch_logs(
            resource_id=state['resource_id'],
            resource_type=state['resource_type'],
            timestamp=state['error_timestamp'],
            project_id=state['project_id'],
            severity=state.get('severity', 'ERROR'),
            custom_filter=state.get('log_filter')
        )

        if not error_logs:
            return {
                "error_logs": [],
                "error_type": "unknown",
                "error_category": "unknown",
                "root_cause": {
                    "category": "unknown",
                    "details": "No error logs found",
                    "confidence": 0.0
                }
            }

        # Combine all logs
        combined_logs = "\n".join(error_logs)

        # Extract error type from first log line
        error_type = "UnknownError"
        if error_logs:
            # Look for common error class patterns
            match = re.search(r'(\w+Error|\w+Exception):', error_logs[0])
            if match:
                error_type = match.group(1)
            # Also check for HTTP status codes
            http_match = re.search(r'(4\d{2}|5\d{2})\s+([\w\s]+)', error_logs[0])
            if http_match:
                error_type = f"HTTP {http_match.group(1)}"

        # Quick pattern matching
        error_category = self._pattern_match_category(combined_logs)

        # LLM-based deep analysis
        logger.info(f"Running LLM analysis for category: {error_category}")

        chain = self.analysis_prompt | self.llm
        response = chain.invoke({
            "service_name": state['service_name'],
            "resource_type": state['resource_type'],
            "error_type": error_type,
            "error_logs": combined_logs[:2000]  # Limit to avoid token limits
        })

        # Parse LLM response (expecting JSON)
        import json
        response_text = ""
        try:
            # Clean response (remove markdown code blocks if present)
            response_text = response.content if hasattr(response, 'content') else str(response)
            response_text = response_text.strip()

            # Remove markdown code blocks
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.startswith("```"):
                response_text = response_text[3:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]

            analysis = json.loads(response_text.strip())

        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse LLM response as JSON: {e}")
            analysis = {
                "root_cause": "Error parsing LLM analysis",
                "confidence": 0.5,
                "key_evidence": [],
                "technical_details": response_text,
                "service_specific_context": ""
            }

        root_cause = {
            "category": error_category,
            "details": analysis.get("root_cause", "Unknown"),
            "confidence": analysis.get("confidence", 0.5),
            "technical_details": analysis.get("technical_details", ""),
            "service_context": analysis.get("service_specific_context", "")
        }

        logger.info(f"Analysis complete: {error_category} (confidence: {root_cause['confidence']})")

        return {
            "error_logs": error_logs,
            "error_type": error_type,
            "error_category": error_category,
            "root_cause": root_cause
        }


def log_analysis_agent(state: ErrorTriageState) -> Dict:
    """
    Agent entry point for LangGraph workflow.

    Args:
        state: Current workflow state

    Returns:
        Dict with updated state fields
    """
    from langchain_google_genai import ChatGoogleGenerativeAI
    import os

    llm = ChatGoogleGenerativeAI(
        model=os.getenv("GEMINI_MODEL", "gemini-2.0-flash-exp"),
        temperature=float(os.getenv("TEMPERATURE", "0.0"))
    )

    analyzer = LogAnalyzerAgent(llm)
    return analyzer.analyze(state)
