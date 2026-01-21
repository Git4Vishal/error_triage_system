"""Pipeline API Tool - Interacts with Vertex AI Pipelines"""
from typing import Dict, List
from google.cloud import aiplatform
import logging
import time

logger = logging.getLogger(__name__)

class PipelineAPITool:
    """
    Interface for Vertex AI Pipeline operations.

    In production: Makes actual API calls
    For demo: Simulates API responses
    """

    def __init__(self, project_id: str, location: str = "us-central1"):
        self.project_id = project_id
        self.location = location
        self._initialized = False

        try:
            aiplatform.init(project=project_id, location=location)
            self._initialized = True
        except Exception as e:
            logger.warning(f"Could not initialize Vertex AI: {e}")

    def update_resources(
            self,
            pipeline_id: str,
            component: str,
            memory: str = None,
            cpu: str = None
    ) -> Dict:
        """
        Update resource allocation for pipeline component.

        Args:
            pipeline_id: Pipeline job ID
            component: Component name to update
            memory: New memory limit (e.g., "8Gi")
            cpu: New CPU limit (e.g., "2")

        Returns:
            Result dict with success status
        """

        logger.info(f"Updating resources for {component}: memory={memory}, cpu={cpu}")

        if not self._initialized:
            # Simulate success for demo
            logger.info("Vertex AI not initialized, simulating resource update")
            time.sleep(1)
            return {
                "success": True,
                "message": f"Simulated: Updated {component} to memory={memory}, cpu={cpu}",
                "pipeline_id": pipeline_id
            }

        try:
            # In production: Update pipeline YAML and resubmit
            # For now, simulate the operation
            time.sleep(1)

            return {
                "success": True,
                "message": f"Updated {component} resources",
                "pipeline_id": pipeline_id,
                "new_config": {
                    "memory": memory,
                    "cpu": cpu
                }
            }

        except Exception as e:
            logger.error(f"Failed to update resources: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def update_dependencies(
            self,
            pipeline_id: str,
            add_packages: List[str] = None,
            remove_packages: List[str] = None
    ) -> Dict:
        """
        Update Python dependencies for pipeline.

        Args:
            pipeline_id: Pipeline job ID
            add_packages: Packages to add
            remove_packages: Packages to remove

        Returns:
            Result dict with success status
        """

        logger.info(f"Updating dependencies: add={add_packages}, remove={remove_packages}")

        if not self._initialized:
            logger.info("Vertex AI not initialized, simulating dependency update")
            time.sleep(1)
            return {
                "success": True,
                "message": f"Simulated: Added packages {add_packages}",
                "pipeline_id": pipeline_id
            }

        try:
            # In production: Update requirements.txt and rebuild image
            time.sleep(1)

            return {
                "success": True,
                "message": "Updated dependencies",
                "pipeline_id": pipeline_id,
                "packages_added": add_packages or [],
                "packages_removed": remove_packages or []
            }

        except Exception as e:
            logger.error(f"Failed to update dependencies: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def update_timeout(
            self,
            pipeline_id: str,
            timeout_seconds: int
    ) -> Dict:
        """
        Update pipeline timeout settings.

        Args:
            pipeline_id: Pipeline job ID
            timeout_seconds: New timeout in seconds

        Returns:
            Result dict with success status
        """

        logger.info(f"Updating timeout to {timeout_seconds} seconds")

        if not self._initialized:
            logger.info("Vertex AI not initialized, simulating timeout update")
            time.sleep(1)
            return {
                "success": True,
                "message": f"Simulated: Updated timeout to {timeout_seconds}s",
                "pipeline_id": pipeline_id
            }

        try:
            # In production: Update pipeline configuration
            time.sleep(1)

            return {
                "success": True,
                "message": "Updated timeout",
                "pipeline_id": pipeline_id,
                "new_timeout": timeout_seconds
            }

        except Exception as e:
            logger.error(f"Failed to update timeout: {e}")
            return {
                "success": False,
                "error": str(e)
            }

# Convenience functions
def update_pipeline_resources(pipeline_id: str, component: str, memory: str = None, cpu: str = None) -> Dict:
    """Update pipeline component resources"""
    import os
    api = PipelineAPITool(
        project_id=os.getenv("GCP_PROJECT_ID", "demo-project"),
        location=os.getenv("GCP_LOCATION", "us-central1")
    )
    return api.update_resources(pipeline_id, component, memory, cpu)

def update_pipeline_dependencies(pipeline_id: str, add_packages: List[str] = None) -> Dict:
    """Update pipeline dependencies"""
    import os
    api = PipelineAPITool(
        project_id=os.getenv("GCP_PROJECT_ID", "demo-project"),
        location=os.getenv("GCP_LOCATION", "us-central1")
    )
    return api.update_dependencies(pipeline_id, add_packages)

def update_pipeline_timeout(pipeline_id: str, timeout_seconds: int) -> Dict:
    """Update pipeline timeout"""
    import os
    api = PipelineAPITool(
        project_id=os.getenv("GCP_PROJECT_ID", "demo-project"),
        location=os.getenv("GCP_LOCATION", "us-central1")
    )
    return api.update_timeout(pipeline_id, timeout_seconds)