"""Bounded, in-memory generated-result history for one plugin dialog."""

from __future__ import annotations

from dataclasses import dataclass, field
import time

MAX_HISTORY_ENTRIES = 8
MAX_HISTORY_BYTES = 64 * 1024 * 1024
_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


@dataclass(frozen=True)
class HistoryEntry:
    """Contain one generated PNG and non-secret display/placement metadata."""

    image_png: bytes = field(repr=False)
    workflow_name: str
    positive_prompt: str
    result_offset: tuple[int, int] | None
    created_at: str
    job_id: str = ""
    output_filename: str = ""
    workflow_id: str = ""
    workflow_version: str = ""
    workflow_sha256: str = ""
    source_png_sha256: str | None = None
    mask_png_sha256: str | None = None
    output_png_sha256: str = ""

    @property
    def label(self) -> str:
        """Return a compact, single-line selector label."""
        prompt = " ".join(self.positive_prompt.split())
        if len(prompt) > 80:
            prompt = prompt[:77] + "..."
        return f"{self.created_at} · {self.workflow_name} · {prompt}"


class SessionHistory:
    """Retain newest results within fixed count and compressed-byte limits."""

    def __init__(
        self,
        max_entries: int = MAX_HISTORY_ENTRIES,
        max_bytes: int = MAX_HISTORY_BYTES,
    ) -> None:
        """Create empty history with positive, bounded retention limits.

        Args:
            max_entries: Maximum number of generated results to retain.
            max_bytes: Maximum total size of the compressed PNG byte strings.

        Raises:
            ValueError: If either limit is not a positive integer.
        """
        if type(max_entries) is not int or max_entries < 1:
            raise ValueError("History entry limit must be a positive integer.")
        if type(max_bytes) is not int or max_bytes < 1:
            raise ValueError("History byte limit must be a positive integer.")
        self._max_entries = max_entries
        self._max_bytes = max_bytes
        self._entries: list[HistoryEntry] = []
        self._total_bytes = 0

    @property
    def entries(self) -> tuple[HistoryEntry, ...]:
        """Return retained entries in newest-first order."""
        return tuple(self._entries)

    @property
    def total_bytes(self) -> int:
        """Return the current compressed PNG memory budget consumed."""
        return self._total_bytes

    def add(
        self,
        image_png: bytes,
        workflow_name: str,
        positive_prompt: str,
        result_offset: tuple[int, int] | None,
        job_id: str = "",
        output_filename: str = "",
        workflow_id: str = "",
        workflow_version: str = "",
        workflow_sha256: str = "",
        source_png_sha256: str | None = None,
        mask_png_sha256: str | None = None,
        output_png_sha256: str = "",
    ) -> HistoryEntry:
        """Add one verified PNG and evict oldest entries as necessary.

        No API key, client, account identifier, or generation credentials are
        accepted or stored. The input byte string is retained only in memory.

        Args:
            image_png: Downloaded PNG bytes already validated by the Cloud client.
            workflow_name: Display name of the workflow used for the result.
            positive_prompt: Prompt text used only as a local selector label.
            result_offset: Original source-layer offset, or None for centering.
            job_id: Owned Cloud job identifier, empty only for legacy callers.
            output_filename: Cloud output PNG filename.
            workflow_id: Selected local or saved-Cloud workflow identifier.
            workflow_version: Displayed workflow version/source revision.
            workflow_sha256: Digest of the exact submitted API workflow.
            source_png_sha256: Digest of the uploaded source PNG, when present.
            mask_png_sha256: Digest of the uploaded mask PNG, when present.
            output_png_sha256: Digest of the downloaded output PNG.

        Returns:
            The immutable newest history entry.

        Raises:
            ValueError: If the PNG is invalid or alone exceeds the byte limit.
        """
        if not isinstance(image_png, bytes) or not image_png.startswith(_PNG_SIGNATURE):
            raise ValueError("Only generated PNG results can enter session history.")
        if len(image_png) > self._max_bytes:
            raise ValueError("The generated PNG exceeds the session-history limit.")
        entry = HistoryEntry(
            image_png=image_png,
            workflow_name=workflow_name,
            positive_prompt=positive_prompt,
            result_offset=result_offset,
            created_at=time.strftime("%H:%M:%S"),
            job_id=job_id,
            output_filename=output_filename,
            workflow_id=workflow_id,
            workflow_version=workflow_version,
            workflow_sha256=workflow_sha256,
            source_png_sha256=source_png_sha256,
            mask_png_sha256=mask_png_sha256,
            output_png_sha256=output_png_sha256,
        )
        self._entries.insert(0, entry)
        self._total_bytes += len(image_png)
        while (
            len(self._entries) > self._max_entries
            or self._total_bytes > self._max_bytes
        ):
            removed = self._entries.pop()
            self._total_bytes -= len(removed.image_png)
        return entry

    def clear(self) -> None:
        """Release every retained result and reset the byte count."""
        self._entries.clear()
        self._total_bytes = 0
