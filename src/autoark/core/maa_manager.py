"""MAA Resource + Tasker lifecycle management."""

from __future__ import annotations

from typing import Any, Optional

from loguru import logger
from maa.controller import AdbController
from maa.resource import Resource
from maa.tasker import Tasker

from autoark.core.config import MAAConfig


class MAAManager:
    """Manages MAA Resource loading, Tasker creation, and task execution."""

    def __init__(self, config: MAAConfig) -> None:
        self.config = config
        self.resource = Resource()
        self.tasker = Tasker()
        self._controller: Optional[AdbController] = None

    def load_resources(self) -> None:
        """Load pipeline JSON, template images, and OCR models from the resource directory."""
        resource_dir = self.config.resource_dir.resolve()
        if not resource_dir.exists():
            raise FileNotFoundError(f"Resource directory not found: {resource_dir}")

        logger.info(f"Loading MAA resources from {resource_dir}")
        self.resource.post_bundle(resource_dir).wait()

        if not self.resource.loaded:
            raise RuntimeError("Failed to load MAA resources")
        logger.info("MAA resources loaded successfully")

    def bind(self, controller: AdbController) -> None:
        """Bind controller and resource to the tasker."""
        self._controller = controller

        # Apply tasker settings
        if self.config.save_draw:
            Tasker.set_save_draw(True)
        if self.config.debug_mode:
            Tasker.set_debug_mode(True)

        log_dir = self.config.user_dir / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        Tasker.set_log_dir(str(log_dir))

        # Set screenshot scaling
        if self.config.screenshot_target_long_side:
            controller.set_screenshot_target_long_side(
                self.config.screenshot_target_long_side
            )

        self.tasker.bind(self.resource, controller)
        if not self.tasker.inited:
            raise RuntimeError("Failed to initialize MAA Tasker")
        logger.info("MAA Tasker initialized")

    def run_task(
        self,
        entry: str,
        pipeline_override: Optional[dict[str, Any]] = None,
    ):
        """Run a pipeline task by entry name.

        Returns the TaskDetail on completion.
        """
        logger.debug(f"Running task: {entry}")
        job = self.tasker.post_task(entry, pipeline_override or {})
        task_detail = job.wait().get()
        logger.debug(f"Task '{entry}' finished, status: {task_detail.status}")
        return task_detail

    def get_latest_node(self, task_name: str):
        """Query the latest result for a named pipeline node."""
        return self.tasker.get_latest_node(task_name)

    @property
    def controller(self) -> AdbController:
        if self._controller is None:
            raise RuntimeError("Controller not bound. Call bind() first.")
        return self._controller
