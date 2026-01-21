"""Remediation Executor Agent - Applies automated fixes for any GCP service"""
from typing import Dict
from ..graph.state import ErrorTriageState
import logging
import time

logger = logging.getLogger(__name__)

class RemediationExecutorAgent:
    """
    Applies automated fixes for known error types across GCP services.

    Supports auto-remediation for:
    - Resource exhaustion (increase memory/CPU)
    - Dependency errors (update requirements)
    - Timeouts (increase timeout settings)
    - Configuration errors (fix common misconfigurations)
    - Network errors (restart services)

    Works with: Cloud Run, Cloud Functions, GKE, Vertex AI, and more.
    """

    AUTO_FIXABLE_CATEGORIES = {
        "resource_exhaustion": {
            "can_auto_fix": True,
            "fix_function": "_fix_resource_exhaustion",
            "description": "Automatically increase resource allocation"
        },
        "dependency_error": {
            "can_auto_fix": True,
            "fix_function": "_fix_dependency_error",
            "description": "Update dependencies/packages"
        },
        "timeout": {
            "can_auto_fix": True,
            "fix_function": "_fix_timeout",
            "description": "Extend timeout settings"
        },
        "configuration_error": {
            "can_auto_fix": False,  # Usually requires manual review
            "fix_function": None,
            "description": "Configuration issues require manual review"
        },
        "permission_error": {
            "can_auto_fix": False,  # Requires manual IAM changes
            "fix_function": None,
            "description": "IAM permissions require manual intervention"
        },
        "data_error": {
            "can_auto_fix": False,  # Data quality issues need human review
            "fix_function": None,
            "description": "Data quality issues require manual review"
        },
        "network_error": {
            "can_auto_fix": True,
            "fix_function": "_fix_network_error",
            "description": "Restart service to resolve transient network issues"
        }
    }

    def is_auto_fixable(self, error_category: str) -> bool:
        """Check if error category can be auto-fixed"""

        category_config = self.AUTO_FIXABLE_CATEGORIES.get(
            error_category,
            {"can_auto_fix": False}
        )
        return category_config["can_auto_fix"]

    def _fix_resource_exhaustion(
            self,
            state: ErrorTriageState
    ) -> Dict[str, str]:
        """
        Fix resource exhaustion by increasing allocation.

        Works for: Cloud Run, Cloud Functions, GKE, Vertex AI
        """

        logger.info("Applying resource exhaustion fix")
        service_type = state['service_name']
        resource_id = state['resource_id']

        # Simulate fix (in production, this would call GCP APIs)
        time.sleep(2)  # Simulate API call

        from ..tools.remediation_actions import increase_resources

        # Determine appropriate resource increases based on service type
        if service_type in ["cloud_run", "cloud_function"]:
            memory = "1Gi"  # Increase to 1GB
            cpu = "2"       # Increase to 2 CPUs
        elif service_type == "gke":
            memory = "2Gi"  # Increase to 2GB for containers
            cpu = "1000m"   # 1 CPU core
        elif service_type == "vertex_ai":
            memory = "8Gi"  # Increase to 8GB for ML workloads
            cpu = "2"
        else:
            memory = "1Gi"
            cpu = "1"

        result = increase_resources(
            resource_id=resource_id,
            service_type=service_type,
            memory=memory,
            cpu=cpu,
            project_id=state['project_id']
        )

        if result["success"]:
            return {
                "status": "success",
                "message": f"Increased resources for {service_type}: memory={memory}, cpu={cpu}",
                "action_taken": "increase_resources",
                "new_config": {"memory": memory, "cpu": cpu}
            }
        else:
            return {
                "status": "failed",
                "message": result.get("error", "Unknown error"),
                "action_taken": "increase_resources"
            }

    def _fix_dependency_error(
            self,
            state: ErrorTriageState
    ) -> Dict[str, str]:
        """
        Fix dependency errors by updating requirements.

        In production: Creates PR or updates deployment config
        For demo: Simulates the fix
        """

        logger.info("Applying dependency fix")

        # Extract missing package from error logs
        error_logs = state.get('error_logs', [])
        missing_package = "unknown"

        for log in error_logs:
            if "No module named" in log:
                # Extract package name
                import re
                match = re.search(r"No module named ['\"]([^'\"]+)['\"]", log)
                if match:
                    missing_package = match.group(1)
                    break

        # Simulate fix
        time.sleep(2)

        from ..tools.remediation_actions import update_dependencies

        # Map common package names to their pip equivalents
        package_mapping = {
            "sklearn": "scikit-learn==1.3.0",
            "cv2": "opencv-python==4.8.0",
            "PIL": "Pillow==10.0.0"
        }

        package_to_add = package_mapping.get(missing_package, f"{missing_package}==latest")

        result = update_dependencies(
            resource_id=state['resource_id'],
            service_type=state['service_name'],
            packages=[package_to_add],
            project_id=state['project_id']
        )

        if result["success"]:
            return {
                "status": "success",
                "message": f"Added {package_to_add} to dependencies",
                "action_taken": "update_dependencies",
                "packages_added": [package_to_add]
            }
        else:
            return {
                "status": "failed",
                "message": result.get("error", "Unknown error"),
                "action_taken": "update_dependencies"
            }

    def _fix_timeout(
            self,
            state: ErrorTriageState
    ) -> Dict[str, str]:
        """
        Fix timeout by increasing timeout settings.

        Applicable to: Cloud Run, Cloud Functions, Vertex AI
        """

        logger.info("Applying timeout fix")
        service_type = state['service_name']

        time.sleep(2)

        from ..tools.remediation_actions import extend_timeout

        # Determine appropriate timeout based on service type
        if service_type == "cloud_function":
            timeout_seconds = 540  # Max for Cloud Functions (9 minutes)
        elif service_type == "cloud_run":
            timeout_seconds = 3600  # 1 hour
        elif service_type == "vertex_ai":
            timeout_seconds = 7200  # 2 hours for ML workloads
        else:
            timeout_seconds = 600  # 10 minutes default

        result = extend_timeout(
            resource_id=state['resource_id'],
            service_type=service_type,
            timeout_seconds=timeout_seconds,
            project_id=state['project_id']
        )

        if result["success"]:
            return {
                "status": "success",
                "message": f"Increased timeout to {timeout_seconds} seconds",
                "action_taken": "extend_timeout",
                "new_timeout": timeout_seconds
            }
        else:
            return {
                "status": "failed",
                "message": result.get("error", "Unknown error"),
                "action_taken": "extend_timeout"
            }

    def _fix_network_error(
            self,
            state: ErrorTriageState
    ) -> Dict[str, str]:
        """
        Fix transient network errors by restarting the service.

        Applicable to most GCP services
        """

        logger.info("Applying network error fix - restarting service")

        time.sleep(2)

        from ..tools.remediation_actions import restart_resource

        result = restart_resource(
            resource_id=state['resource_id'],
            service_type=state['service_name'],
            project_id=state['project_id']
        )

        if result["success"]:
            return {
                "status": "success",
                "message": f"Restarted {state['service_name']} service",
                "action_taken": "restart_service"
            }
        else:
            return {
                "status": "failed",
                "message": result.get("error", "Unknown error"),
                "action_taken": "restart_service"
            }

    def execute_fix(self, state: ErrorTriageState) -> Dict:
        """
        Execute automated fix based on error category.

        Returns:
            Dict with is_auto_fixable, auto_fix_applied, fix_result
        """

        error_category = state.get("error_category", "unknown")
        confidence = state.get("root_cause", {}).get("confidence", 0.0)

        # Check if auto-fixable
        is_auto_fixable = self.is_auto_fixable(error_category)

        if not is_auto_fixable:
            logger.info(f"Category {error_category} is not auto-fixable")
            category_info = self.AUTO_FIXABLE_CATEGORIES.get(error_category, {})
            description = category_info.get("description", "Unknown error category")

            return {
                "is_auto_fixable": False,
                "auto_fix_applied": False,
                "fix_result": {
                    "status": "manual_intervention_required",
                    "message": f"{description}",
                    "reason": f"Error category '{error_category}' requires manual remediation"
                }
            }

        # Check confidence threshold
        if confidence < 0.7:
            logger.info(f"Confidence too low ({confidence:.2f}) for auto-fix, requiring manual review")
            return {
                "is_auto_fixable": True,
                "auto_fix_applied": False,
                "fix_result": {
                    "status": "manual_intervention_required",
                    "message": "Confidence too low for automated fix",
                    "reason": f"Root cause confidence ({confidence:.2f}) below threshold (0.7)"
                }
            }

        # Get fix function
        fix_function_name = self.AUTO_FIXABLE_CATEGORIES[error_category]["fix_function"]
        fix_function = getattr(self, fix_function_name)

        # Apply fix
        logger.info(f"Executing auto-fix for {error_category}")
        fix_result = fix_function(state)

        success = fix_result.get("status") == "success"

        return {
            "is_auto_fixable": True,
            "auto_fix_applied": success,
            "fix_result": fix_result
        }

def remediation_agent(state: ErrorTriageState) -> Dict:
    """
    Agent entry point for LangGraph workflow.
    """
    executor = RemediationExecutorAgent()
    return executor.execute_fix(state)
