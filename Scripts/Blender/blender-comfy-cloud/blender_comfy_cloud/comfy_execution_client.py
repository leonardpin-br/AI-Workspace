"""Explicit execution facade for Comfy Cloud and loopback ComfyUI backends.

Backend selection is mandatory and stable for the life of a client. The facade
never probes a server, detects a backend, or falls back to another backend.
"""

from __future__ import annotations

from typing import Any, Callable, Mapping, Optional

from .comfy_cloud_client import ComfyCloudClient, ComfyCloudError
from .local_comfyui_client import LocalComfyUIClient, LocalComfyUIError


ProgressCallback = Callable[[Mapping[str, Any]], None]
CancelCallback = Callable[[], bool]


class ComfyExecutionError(RuntimeError):
    """Report a normalized execution-backend failure without credentials."""


class ComfyExecutionClient:
    """Delegate execution operations to one explicitly selected backend.

    Construction only validates configuration and creates the selected client;
    it performs no network requests.

    Args:
        backend: Exactly ``"cloud"`` or ``"local"``.
        api_key: Comfy Cloud API key. Required for Cloud and unused for local.
        local_base_url: Explicit loopback URL used only by the local backend.
        request_timeout: Timeout for each backend HTTP request in seconds.

    Raises:
        ValueError: If the backend or selected backend configuration is invalid.
    """

    def __init__(
        self,
        backend: str,
        api_key: str = "",
        local_base_url: str = "http://127.0.0.1:8188",
        request_timeout: float = 30.0,
    ) -> None:
        if backend not in {"cloud", "local"}:
            raise ValueError("backend must be exactly 'cloud' or 'local'.")
        self.backend = backend
        self._api_key = api_key if isinstance(api_key, str) else ""
        if backend == "cloud":
            self._client: Any = ComfyCloudClient(
                api_key=api_key, request_timeout=request_timeout
            )
        else:
            self._client = LocalComfyUIClient(
                base_url=local_base_url, request_timeout=request_timeout
            )
        self.supports_uploads = True
        self.supports_cancellation = backend == "cloud"

    def upload_bytes(
        self,
        data: bytes,
        filename: str = "image.png",
        content_type: Optional[str] = None,
    ) -> str:
        """Upload image bytes to the selected backend and return their remote name."""
        return self._invoke(
            self._client.upload_bytes, data, filename, content_type
        )

    def submit(self, workflow: Mapping[str, Any]) -> str:
        """Submit one workflow once to the selected backend."""
        return self._invoke(self._client.submit, workflow)

    def wait_for_job(
        self,
        prompt_id: str,
        total_timeout: float = 900.0,
        poll_interval: float = 2.0,
        progress: Optional[ProgressCallback] = None,
        cancel_requested: Optional[CancelCallback] = None,
        cancel_sent: Optional[Callable[[], None]] = None,
    ) -> Mapping[str, Any]:
        """Wait for a job using the common polling and cancellation contract.

        Local ComfyUI accepts the common callbacks but reports cancellation as
        unsupported when ``cancel_requested`` returns ``True``.
        """
        return self._invoke(
            self._client.wait_for_job,
            prompt_id,
            total_timeout=total_timeout,
            poll_interval=poll_interval,
            progress=progress,
            cancel_requested=cancel_requested,
            cancel_sent=cancel_sent,
        )

    def download_output_bytes(
        self,
        filename: str,
        subfolder: str = "",
        output_type: str = "output",
        max_bytes: int = 100 * 1024 * 1024,
    ) -> bytes:
        """Download one output descriptor with the selected backend's byte limit."""
        return self._invoke(
            self._client.download_output_bytes,
            filename,
            subfolder,
            output_type,
            max_bytes=max_bytes,
        )

    def cancel_job(self, prompt_id: str) -> Mapping[str, Any]:
        """Request Cloud cancellation or report local cancellation as unsupported."""
        return self._invoke(self._client.cancel_job, prompt_id)

    def _invoke(
        self, operation: Callable[..., Any], *args: Any, **kwargs: Any
    ) -> Any:
        try:
            return operation(*args, **kwargs)
        except (ComfyCloudError, LocalComfyUIError) as error:
            message = str(error)
            if self._api_key:
                message = message.replace(self._api_key, "[redacted]")
            raise ComfyExecutionError(message) from None


__all__ = ["ComfyExecutionClient", "ComfyExecutionError"]
