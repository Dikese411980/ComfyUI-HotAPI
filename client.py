"""HTTP client and tensor helpers for the HotAPI ComfyUI nodes."""

from __future__ import annotations

import io
import os
import time
from typing import Any

import numpy as np
import requests
from PIL import Image

DEFAULT_BASE_URL = "https://api.hotapi.ai"
TERMINAL_STATUSES = frozenset({"succeeded", "failed", "cancelled", "expired"})


def resolve_api_key(api_key: str = "") -> str:
    """Return explicit api_key or fall back to HOTAPI_API_KEY env var."""
    key = (api_key or "").strip() or os.environ.get("HOTAPI_API_KEY", "").strip()
    if not key:
        raise ValueError(
            "Missing HotAPI API key. Provide it in the node's api_key field "
            "or set the HOTAPI_API_KEY environment variable. "
            "Create a key at https://hotapi.ai/dashboard/api-keys"
        )
    return key


def tensor_to_png_bytes(image: Any) -> bytes:
    """Convert a ComfyUI IMAGE tensor/array ([B, H, W, C] or [H, W, C], float 0..1) to PNG bytes."""
    arr = image
    if hasattr(arr, "detach"):
        arr = arr.detach().cpu().numpy()
    else:
        arr = np.asarray(arr)

    if arr.ndim == 4:
        arr = arr[0]
    if arr.ndim != 3 or arr.shape[2] not in (3, 4):
        raise ValueError(f"Expected IMAGE shape (B,H,W,C) or (H,W,C), got {arr.shape}")

    arr = np.clip(arr * 255.0, 0, 255).astype(np.uint8)
    mode = "RGBA" if arr.shape[2] == 4 else "RGB"
    img = Image.fromarray(arr, mode=mode)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def image_bytes_to_tensor(data: bytes) -> Any:
    """Convert image bytes to a ComfyUI IMAGE tensor ([1, H, W, 3] float32 in 0..1)."""
    img = Image.open(io.BytesIO(data)).convert("RGB")
    arr = np.asarray(img, dtype=np.float32) / 255.0
    arr = arr[np.newaxis, ...]
    try:
        import torch  # type: ignore

        return torch.from_numpy(arr)
    except ImportError:
        return arr


def download_image_as_tensor(url: str, timeout: float = 60.0) -> Any:
    """Download an image URL and return a ComfyUI IMAGE tensor."""
    resp = requests.get(url, timeout=timeout)
    resp.raise_for_status()
    return image_bytes_to_tensor(resp.content)


def _find_first_https_url(obj: Any) -> str | None:
    if isinstance(obj, str) and obj.startswith("https://"):
        return obj
    if isinstance(obj, list):
        for item in obj:
            found = _find_first_https_url(item)
            if found:
                return found
    if isinstance(obj, dict):
        for val in obj.values():
            found = _find_first_https_url(val)
            if found:
                return found
    return None


def extract_media_url(task_data: dict[str, Any]) -> str:
    """Extract the primary output media URL from a succeeded HotAPI task payload."""
    output = task_data.get("output") or {}
    if isinstance(output, dict):
        for key in ("video_url", "image_url", "url"):
            val = output.get(key)
            if isinstance(val, str) and val.startswith("http"):
                return val
        for list_key in ("videos", "images", "urls", "outputs"):
            items = output.get(list_key)
            if isinstance(items, list) and items:
                first = items[0]
                if isinstance(first, str) and first.startswith("http"):
                    return first
                if isinstance(first, dict):
                    for k in ("url", "video_url", "image_url"):
                        u = first.get(k)
                        if isinstance(u, str) and u.startswith("http"):
                            return u
    found = _find_first_https_url(output)
    if found:
        return found
    raise RuntimeError(f"Task {task_data.get('id', '?')} succeeded but returned no media URL.")


class HotAPIClient:
    """Minimal REST client for https://api.hotapi.ai."""

    def __init__(
        self,
        api_key: str = "",
        base_url: str = DEFAULT_BASE_URL,
        session: requests.Session | None = None,
    ) -> None:
        self.api_key = resolve_api_key(api_key)
        self.base_url = base_url.rstrip("/")
        self.session = session or requests.Session()

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "User-Agent": "ComfyUI-HotAPI/0.1.0",
        }

    def _raise_for_api_error(self, resp: requests.Response) -> None:
        if resp.status_code < 400:
            return
        detail = ""
        try:
            body = resp.json()
            err = body.get("error") if isinstance(body, dict) else None
            if isinstance(err, dict):
                detail = err.get("message") or err.get("code") or str(err)
            elif isinstance(err, str):
                detail = err
            elif isinstance(body, dict):
                detail = body.get("message") or str(body)
        except Exception:
            detail = resp.text[:300]
        raise RuntimeError(f"HotAPI HTTP {resp.status_code}: {detail}")

    def upload_image_bytes(self, png_bytes: bytes, filename: str = "image.png", timeout: float = 60.0) -> str:
        """Upload raw PNG bytes via POST /v1/uploads and return the hosted HTTPS URL."""
        url = f"{self.base_url}/v1/uploads"
        files = {"file": (filename, png_bytes, "image/png")}
        resp = self.session.post(url, headers=self._headers(), files=files, timeout=timeout)
        self._raise_for_api_error(resp)
        data = resp.json()
        media_url = data.get("url")
        if not media_url or not isinstance(media_url, str):
            raise RuntimeError(f"HotAPI /v1/uploads returned unexpected response: {data}")
        return media_url

    def upload_image_tensor(self, image: Any) -> str:
        """Encode a ComfyUI IMAGE tensor to PNG and upload it via /v1/uploads."""
        return self.upload_image_bytes(tensor_to_png_bytes(image))

    def get_balance(self, timeout: float = 30.0) -> dict[str, Any]:
        """Call GET /v1/balance and return the balance dictionary."""
        url = f"{self.base_url}/v1/balance"
        resp = self.session.get(url, headers=self._headers(), timeout=timeout)
        self._raise_for_api_error(resp)
        return resp.json()

    def get_task(self, task_id: str, timeout: float = 30.0) -> dict[str, Any]:
        """Fetch current task status via GET /v1/tasks/{id}."""
        url = f"{self.base_url}/v1/tasks/{task_id}"
        resp = self.session.get(url, headers=self._headers(), timeout=timeout)
        self._raise_for_api_error(resp)
        return resp.json()

    def submit_and_poll(
        self,
        endpoint: str,
        payload: dict[str, Any],
        poll_interval: float = 3.0,
        timeout: float = 600.0,
        request_timeout: float = 60.0,
    ) -> dict[str, Any]:
        """POST /v1/<endpoint> and poll GET /v1/tasks/{id} until terminal state."""
        path = endpoint.lstrip("/")
        if not path.startswith("v1/"):
            path = f"v1/{path}"
        url = f"{self.base_url}/{path}"
        headers = {**self._headers(), "Content-Type": "application/json"}
        resp = self.session.post(url, headers=headers, json=payload, timeout=request_timeout)
        self._raise_for_api_error(resp)
        task = resp.json()
        task_id = task.get("id")
        if not task_id:
            raise RuntimeError(f"HotAPI {path} returned no task id: {task}")

        deadline = time.monotonic() + timeout
        current = task
        while True:
            status = current.get("status")
            if status in TERMINAL_STATUSES:
                if status == "succeeded":
                    return current
                err = current.get("error") or {}
                msg = err.get("message") if isinstance(err, dict) else str(err)
                raise RuntimeError(f"HotAPI task {task_id} ended with status={status}: {msg or 'unknown error'}")
            if time.monotonic() >= deadline:
                raise TimeoutError(f"HotAPI task {task_id} timed out after {timeout:.0f}s (last status={status}).")
            if poll_interval > 0:
                time.sleep(poll_interval)
            current = self.get_task(task_id, timeout=request_timeout)
