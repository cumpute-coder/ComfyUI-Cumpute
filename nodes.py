"""
ComfyUI-Cumpute — Unfiltered 736p HD Video (+ Native Synced Audio) API Nodes.
https://cumpute.xyz · $0.04/s retail ($0.0267/s bulk) · 6 free 3s clips via Telegram API key.
"""

import base64
import io
import json
import os
import time
import urllib.error
import urllib.request

import numpy as np
from PIL import Image

try:
    import torch
except ImportError:  # pragma: no cover
    torch = None

try:
    import folder_paths
except ImportError:  # pragma: no cover
    folder_paths = None

DEFAULT_API_BASE = "https://cumpute.xyz"


def _resolve_api_key(explicit_key: str) -> str:
    key = (explicit_key or os.environ.get("CUMPUTE_API_KEY") or "").strip()
    if not key:
        raise ValueError(
            "Missing Cumpute API key. Pass api_key or set CUMPUTE_API_KEY "
            "(mint at https://cumpute.xyz/account — Telegram sign-in includes 6 free 3s clips)."
        )
    return key


def _tensor_to_data_uri(image_tensor) -> str:
    arr = image_tensor[0].detach().cpu().numpy() if hasattr(image_tensor, "detach") else np.asarray(image_tensor[0])
    arr = np.clip(arr * 255.0, 0, 255).astype(np.uint8)
    pil = Image.fromarray(arr).convert("RGB")
    buf = io.BytesIO()
    pil.save(buf, format="JPEG", quality=92)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


def _http_json(method: str, api_base: str, path: str, api_key: str, payload: dict | None = None) -> dict:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        f"{api_base.rstrip('/')}{path}",
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "ComfyUI-Cumpute/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Cumpute API HTTP {e.code} on {method} {path}: {body}") from e


def _poll_and_download(api_base: str, api_key: str, job_id: str, ext: str, shred_after: bool, prefix: str) -> tuple[str, bytes]:
    deadline = time.time() + 360
    while time.time() < deadline:
        res = _http_json("GET", api_base, f"/v1/jobs/{job_id}", api_key)
        status = res.get("job", {}).get("status")
        if status == "completed":
            break
        if status == "failed":
            raise RuntimeError(f"Cumpute job {job_id} failed: {json.dumps(res)}")
        time.sleep(3)
    else:
        raise TimeoutError(f"Timed out waiting for Cumpute job {job_id}")

    dl_req = urllib.request.Request(
        f"{api_base.rstrip('/')}/v1/jobs/{job_id}/file",
        headers={"Authorization": f"Bearer {api_key}", "User-Agent": "ComfyUI-Cumpute/1.0"},
    )
    with urllib.request.urlopen(dl_req, timeout=120) as resp:
        raw_bytes = resp.read()

    out_dir = folder_paths.get_output_directory() if folder_paths is not None else os.getcwd()
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f"{prefix}_{job_id}.{ext}")
    with open(out_path, "wb") as f:
        f.write(raw_bytes)

    if shred_after:
        try:
            _http_json("DELETE", api_base, f"/v1/jobs/{job_id}", api_key)
        except Exception:
            pass

    return out_path, raw_bytes


def _canvas_from_orientation(orientation: str) -> list[int]:
    return [1280, 736] if orientation == "landscape (1280x736)" else [736, 1280]


class CumputeTextToVideo:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": "Warm cinematic lighting, natural motion and ambient audio"}),
                "duration": ([3, 5, 7, 10], {"default": 3}),
                "orientation": (["portrait (736x1280)", "landscape (1280x736)"], {"default": "portrait (736x1280)"}),
                "seed": ("INT", {"default": -1, "min": -1, "max": 2147483647}),
                "shred_after_download": ("BOOLEAN", {"default": True}),
            },
            "optional": {
                "api_key": ("STRING", {"default": "", "multiline": False}),
                "api_base": ("STRING", {"default": DEFAULT_API_BASE, "multiline": False}),
            },
        }

    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("video_path", "job_id")
    FUNCTION = "generate"
    CATEGORY = "Cumpute"

    def generate(self, prompt, duration, orientation, seed, shred_after_download, api_key="", api_base=DEFAULT_API_BASE):
        key = _resolve_api_key(api_key)
        payload = {
            "model": "h3-turbo-spicy",
            "mode": "text2va",
            "duration": int(duration),
            "canvas": _canvas_from_orientation(orientation),
            "prompt": prompt,
        }
        if seed >= 0:
            payload["seed"] = int(seed)
        submit = _http_json("POST", api_base, "/v1/video", key, payload)
        job_id = submit["job"]["jobId"]
        video_path, _ = _poll_and_download(api_base, key, job_id, "mp4", shred_after_download, "cumpute_t2v")
        return (video_path, job_id)


class CumputeRefToVideo:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "ref_1": ("IMAGE",),
                "prompt": ("STRING", {"multiline": True, "default": "Smooth natural motion with synced ambient audio"}),
                "duration": ([3, 5, 7, 10], {"default": 3}),
                "orientation": (["portrait (736x1280)", "landscape (1280x736)"], {"default": "portrait (736x1280)"}),
                "seed": ("INT", {"default": -1, "min": -1, "max": 2147483647}),
                "shred_after_download": ("BOOLEAN", {"default": True}),
            },
            "optional": {
                "ref_2": ("IMAGE",),
                "ref_3": ("IMAGE",),
                "api_key": ("STRING", {"default": "", "multiline": False}),
                "api_base": ("STRING", {"default": DEFAULT_API_BASE, "multiline": False}),
            },
        }

    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("video_path", "job_id")
    FUNCTION = "generate"
    CATEGORY = "Cumpute"

    def generate(
        self,
        ref_1,
        prompt,
        duration,
        orientation,
        seed,
        shred_after_download,
        ref_2=None,
        ref_3=None,
        api_key="",
        api_base=DEFAULT_API_BASE,
    ):
        key = _resolve_api_key(api_key)
        inputs = [{"role": "reference_image", "dataUri": _tensor_to_data_uri(ref_1)}]
        if ref_2 is not None:
            inputs.append({"role": "reference_image", "dataUri": _tensor_to_data_uri(ref_2)})
        if ref_3 is not None:
            inputs.append({"role": "reference_image", "dataUri": _tensor_to_data_uri(ref_3)})
        payload = {
            "model": "h3-turbo-spicy",
            "mode": "ref2va",
            "duration": int(duration),
            "canvas": _canvas_from_orientation(orientation),
            "prompt": prompt,
            "inputs": inputs,
        }
        if seed >= 0:
            payload["seed"] = int(seed)
        submit = _http_json("POST", api_base, "/v1/video", key, payload)
        job_id = submit["job"]["jobId"]
        video_path, _ = _poll_and_download(api_base, key, job_id, "mp4", shred_after_download, "cumpute_ref2v")
        return (video_path, job_id)


class CumputeFirstLastFrameVideo:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "first_frame": ("IMAGE",),
                "prompt": ("STRING", {"multiline": True, "default": "Continuous natural transition from opening frame"}),
                "duration": ([3, 5, 7, 10], {"default": 3}),
                "orientation": (["portrait (736x1280)", "landscape (1280x736)"], {"default": "portrait (736x1280)"}),
                "seed": ("INT", {"default": -1, "min": -1, "max": 2147483647}),
                "shred_after_download": ("BOOLEAN", {"default": True}),
            },
            "optional": {
                "last_frame": ("IMAGE",),
                "api_key": ("STRING", {"default": "", "multiline": False}),
                "api_base": ("STRING", {"default": DEFAULT_API_BASE, "multiline": False}),
            },
        }

    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("video_path", "job_id")
    FUNCTION = "generate"
    CATEGORY = "Cumpute"

    def generate(
        self,
        first_frame,
        prompt,
        duration,
        orientation,
        seed,
        shred_after_download,
        last_frame=None,
        api_key="",
        api_base=DEFAULT_API_BASE,
    ):
        key = _resolve_api_key(api_key)
        inputs = [{"role": "first_frame", "dataUri": _tensor_to_data_uri(first_frame)}]
        if last_frame is not None:
            inputs.append({"role": "last_frame", "dataUri": _tensor_to_data_uri(last_frame)})
        payload = {
            "model": "h3-turbo-spicy",
            "mode": "fl2va",
            "duration": int(duration),
            "canvas": _canvas_from_orientation(orientation),
            "prompt": prompt,
            "inputs": inputs,
        }
        if seed >= 0:
            payload["seed"] = int(seed)
        submit = _http_json("POST", api_base, "/v1/video", key, payload)
        job_id = submit["job"]["jobId"]
        video_path, _ = _poll_and_download(api_base, key, job_id, "mp4", shred_after_download, "cumpute_fl2v")
        return (video_path, job_id)


NODE_CLASS_MAPPINGS = {
    "CumputeTextToVideo": CumputeTextToVideo,
    "CumputeRefToVideo": CumputeRefToVideo,
    "CumputeFirstLastFrameVideo": CumputeFirstLastFrameVideo,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "CumputeTextToVideo": "Cumpute Text-to-Video + Audio ($0.04/s)",
    "CumputeRefToVideo": "Cumpute 1-3 Ref Image-to-Video + Audio",
    "CumputeFirstLastFrameVideo": "Cumpute First/Last-Frame Video (FL2VA)",
}
