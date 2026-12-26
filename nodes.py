"""ComfyUI node definitions for the HotAPI multimodal API gateway."""

from __future__ import annotations

from typing import Any

from .client import HotAPIClient, download_image_as_tensor, extract_media_url

CATEGORY = "HotAPI"


def _resolve_image_url(client: HotAPIClient, image: Any = None, image_url: str = "") -> str:
    cleaned = (image_url or "").strip()
    if cleaned:
        return cleaned
    if image is not None:
        return client.upload_image_tensor(image)
    raise ValueError("Provide either an IMAGE input or a non-empty image_url.")


def _api_key_input() -> dict[str, Any]:
    return {
        "api_key": (
            "STRING",
            {
                "default": "",
                "multiline": False,
                "tooltip": "Optional. Falls back to the HOTAPI_API_KEY environment variable.",
            },
        )
    }


class HotAPISeedance26T2V:
    """Generate a video from text using Seedance 2.6 via HotAPI."""

    @classmethod
    def INPUT_TYPES(cls) -> dict[str, Any]:
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "duration_seconds": (
                    "INT",
                    {"default": 5, "min": -1, "max": 30, "step": 1, "tooltip": "4-30s, or -1 for auto."},
                ),
                "resolution": (["720p", "1080p", "4k"], {"default": "720p"}),
                "ratio": (["16:9", "9:16", "1:1", "4:3", "3:4", "21:9", "adaptive"], {"default": "16:9"}),
                "generate_audio": ("BOOLEAN", {"default": True}),
            },
            "optional": {
                "seed": ("INT", {"default": -1, "min": -1, "max": 2147483647}),
                **_api_key_input(),
            },
        }

    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("video_url", "task_id")
    FUNCTION = "generate"
    CATEGORY = CATEGORY

    def generate(
        self,
        prompt: str,
        duration_seconds: int = 5,
        resolution: str = "720p",
        ratio: str = "16:9",
        generate_audio: bool = True,
        seed: int = -1,
        api_key: str = "",
    ) -> tuple[str, str]:
        if duration_seconds != -1 and not (4 <= duration_seconds <= 30):
            raise ValueError("duration_seconds must be 4-30 or -1 for auto.")
        client = HotAPIClient(api_key=api_key)
        payload: dict[str, Any] = {
            "prompt": prompt,
            "duration_seconds": int(duration_seconds),
            "resolution": resolution,
            "ratio": ratio,
            "generate_audio": bool(generate_audio),
        }
        if seed >= 0:
            payload["seed"] = int(seed)
        task = client.submit_and_poll("/v1/seedance-2.6-spicy/text-to-video", payload)
        return (extract_media_url(task), str(task["id"]))


class HotAPISeedance26I2V:
    """Generate a video from a start frame image using Seedance 2.6 via HotAPI."""

    @classmethod
    def INPUT_TYPES(cls) -> dict[str, Any]:
        return {
            "required": {
                "duration_seconds": (
                    "INT",
                    {"default": 5, "min": -1, "max": 30, "step": 1, "tooltip": "4-30s, or -1 for auto."},
                ),
                "resolution": (["720p", "1080p", "4k"], {"default": "720p"}),
                "generate_audio": ("BOOLEAN", {"default": True}),
            },
            "optional": {
                "image": ("IMAGE",),
                "image_url": ("STRING", {"default": "", "multiline": False}),
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "last_frame_url": ("STRING", {"default": "", "multiline": False}),
                "seed": ("INT", {"default": -1, "min": -1, "max": 2147483647}),
                **_api_key_input(),
            },
        }

    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("video_url", "task_id")
    FUNCTION = "generate"
    CATEGORY = CATEGORY

    def generate(
        self,
        duration_seconds: int = 5,
        resolution: str = "720p",
        generate_audio: bool = True,
        image: Any = None,
        image_url: str = "",
        prompt: str = "",
        last_frame_url: str = "",
        seed: int = -1,
        api_key: str = "",
    ) -> tuple[str, str]:
        if duration_seconds != -1 and not (4 <= duration_seconds <= 30):
            raise ValueError("duration_seconds must be 4-30 or -1 for auto.")
        client = HotAPIClient(api_key=api_key)
        resolved_url = _resolve_image_url(client, image=image, image_url=image_url)
        payload: dict[str, Any] = {
            "image_url": resolved_url,
            "duration_seconds": int(duration_seconds),
            "resolution": resolution,
            "generate_audio": bool(generate_audio),
        }
        if (prompt or "").strip():
            payload["prompt"] = prompt.strip()
        if (last_frame_url or "").strip():
            payload["last_frame_url"] = last_frame_url.strip()
        if seed >= 0:
            payload["seed"] = int(seed)
        task = client.submit_and_poll("/v1/seedance-2.6-spicy/image-to-video", payload)
        return (extract_media_url(task), str(task["id"]))


class HotAPIWan30Video:
    """Generate a video (T2V or I2V) using Wan 3.0 via HotAPI."""

    @classmethod
    def INPUT_TYPES(cls) -> dict[str, Any]:
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "duration_seconds": ("INT", {"default": 5, "min": 2, "max": 30, "step": 1}),
                "resolution": (["480p", "720p", "1080p"], {"default": "720p"}),
                "ratio": (["adaptive", "16:9", "9:16", "1:1", "4:3", "3:4"], {"default": "adaptive"}),
                "generate_audio": ("BOOLEAN", {"default": True}),
                "prompt_extend": ("BOOLEAN", {"default": False}),
            },
            "optional": {
                "image": ("IMAGE",),
                "image_url": ("STRING", {"default": "", "multiline": False}),
                "last_frame_url": ("STRING", {"default": "", "multiline": False}),
                "seed": ("INT", {"default": -1, "min": -1, "max": 2147483647}),
                **_api_key_input(),
            },
        }

    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("video_url", "task_id")
    FUNCTION = "generate"
    CATEGORY = CATEGORY

    def generate(
        self,
        prompt: str,
        duration_seconds: int = 5,
        resolution: str = "720p",
        ratio: str = "adaptive",
        generate_audio: bool = True,
        prompt_extend: bool = False,
        image: Any = None,
        image_url: str = "",
        last_frame_url: str = "",
        seed: int = -1,
        api_key: str = "",
    ) -> tuple[str, str]:
        client = HotAPIClient(api_key=api_key)
        payload: dict[str, Any] = {
            "duration_seconds": int(duration_seconds),
            "resolution": resolution,
            "ratio": ratio,
            "generate_audio": bool(generate_audio),
            "prompt_extend": bool(prompt_extend),
        }
        if (prompt or "").strip():
            payload["prompt"] = prompt.strip()
        if seed >= 0:
            payload["seed"] = int(seed)

        has_image = image is not None or bool((image_url or "").strip())
        if has_image:
            payload["image_url"] = _resolve_image_url(client, image=image, image_url=image_url)
            if (last_frame_url or "").strip():
                payload["last_frame_url"] = last_frame_url.strip()
            endpoint = "/v1/w3.0-spicy/image-to-video"
        else:
            if not payload.get("prompt"):
                raise ValueError("prompt is required for Wan 3.0 text-to-video.")
            endpoint = "/v1/w3.0-spicy/text-to-video"

        task = client.submit_and_poll(endpoint, payload)
        return (extract_media_url(task), str(task["id"]))


class HotAPIWan27I2V:
    """Animate an image into video using Wan 2.7 via HotAPI."""

    @classmethod
    def INPUT_TYPES(cls) -> dict[str, Any]:
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "duration_seconds": ("INT", {"default": 5, "min": 2, "max": 15, "step": 1}),
                "resolution": (["720p", "1080p"], {"default": "720p"}),
                "prompt_extend": ("BOOLEAN", {"default": False}),
            },
            "optional": {
                "image": ("IMAGE",),
                "image_url": ("STRING", {"default": "", "multiline": False}),
                "negative_prompt": ("STRING", {"multiline": True, "default": ""}),
                "audio_url": ("STRING", {"default": "", "multiline": False}),
                "seed": ("INT", {"default": -1, "min": -1, "max": 2147483647}),
                **_api_key_input(),
            },
        }

    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("video_url", "task_id")
    FUNCTION = "generate"
    CATEGORY = CATEGORY

    def generate(
        self,
        prompt: str,
        duration_seconds: int = 5,
        resolution: str = "720p",
        prompt_extend: bool = False,
        image: Any = None,
        image_url: str = "",
        negative_prompt: str = "",
        audio_url: str = "",
        seed: int = -1,
        api_key: str = "",
    ) -> tuple[str, str]:
        client = HotAPIClient(api_key=api_key)
        resolved_url = _resolve_image_url(client, image=image, image_url=image_url)
        payload: dict[str, Any] = {
            "prompt": prompt,
            "image_url": resolved_url,
            "duration_seconds": int(duration_seconds),
            "resolution": resolution,
            "prompt_extend": bool(prompt_extend),
        }
        if (negative_prompt or "").strip():
            payload["negative_prompt"] = negative_prompt.strip()
        if (audio_url or "").strip():
            payload["audio_url"] = audio_url.strip()
        if seed >= 0:
            payload["seed"] = int(seed)
        task = client.submit_and_poll("/v1/wan-2.7-spicy", payload)
        return (extract_media_url(task), str(task["id"]))


class HotAPISeedream55T2I:
    """Generate an image from text using Seedream 5.5 via HotAPI."""

    @classmethod
    def INPUT_TYPES(cls) -> dict[str, Any]:
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "size": (["1K", "1.5K", "2K", "4K"], {"default": "2K"}),
                "aspect_ratio": (
                    ["auto", "1:1", "4:3", "3:4", "16:9", "9:16", "3:2", "2:3", "21:9"],
                    {"default": "auto"},
                ),
                "output_format": (["png", "jpeg"], {"default": "png"}),
            },
            "optional": {
                "background": (["auto", "transparent", "opaque"], {"default": "auto"}),
                **_api_key_input(),
            },
        }

    RETURN_TYPES = ("IMAGE", "STRING", "STRING")
    RETURN_NAMES = ("image", "image_url", "task_id")
    FUNCTION = "generate"
    CATEGORY = CATEGORY

    def generate(
        self,
        prompt: str,
        size: str = "2K",
        aspect_ratio: str = "auto",
        output_format: str = "png",
        background: str = "auto",
        api_key: str = "",
    ) -> tuple[Any, str, str]:
        if background == "transparent" and output_format != "png":
            raise ValueError("background='transparent' requires output_format='png'.")
        client = HotAPIClient(api_key=api_key)
        payload: dict[str, Any] = {
            "prompt": prompt,
            "size": size,
            "output_format": output_format,
        }
        if background and background != "auto":
            payload["background"] = background
        if aspect_ratio and aspect_ratio != "auto":
            payload["aspect_ratio"] = aspect_ratio
        task = client.submit_and_poll("/v1/seedream-5.5-spicy/text-to-image", payload)
        out_url = extract_media_url(task)
        tensor = download_image_as_tensor(out_url)
        return (tensor, out_url, str(task["id"]))


class HotAPISeedream55Edit:
    """Edit or restyle an image using Seedream 5.5 via HotAPI."""

    @classmethod
    def INPUT_TYPES(cls) -> dict[str, Any]:
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "size": (["1K", "1.5K", "2K", "4K"], {"default": "2K"}),
                "aspect_ratio": (
                    ["auto", "1:1", "4:3", "3:4", "16:9", "9:16", "3:2", "2:3", "21:9"],
                    {"default": "auto"},
                ),
                "output_format": (["png", "jpeg"], {"default": "png"}),
            },
            "optional": {
                "image": ("IMAGE",),
                "image_url": ("STRING", {"default": "", "multiline": False}),
                "background": (["auto", "transparent", "opaque"], {"default": "auto"}),
                **_api_key_input(),
            },
        }

    RETURN_TYPES = ("IMAGE", "STRING", "STRING")
    RETURN_NAMES = ("image", "image_url", "task_id")
    FUNCTION = "generate"
    CATEGORY = CATEGORY

    def generate(
        self,
        prompt: str,
        size: str = "2K",
        aspect_ratio: str = "auto",
        output_format: str = "png",
        image: Any = None,
        image_url: str = "",
        background: str = "auto",
        api_key: str = "",
    ) -> tuple[Any, str, str]:
        if background == "transparent" and output_format != "png":
            raise ValueError("background='transparent' requires output_format='png'.")
        client = HotAPIClient(api_key=api_key)
        resolved_url = _resolve_image_url(client, image=image, image_url=image_url)
        payload: dict[str, Any] = {
            "image": resolved_url,
            "prompt": prompt,
            "size": size,
            "output_format": output_format,
        }
        if background and background != "auto":
            payload["background"] = background
        if aspect_ratio and aspect_ratio != "auto":
            payload["aspect_ratio"] = aspect_ratio
        task = client.submit_and_poll("/v1/seedream-5.5-spicy/image-edit", payload)
        out_url = extract_media_url(task)
        tensor = download_image_as_tensor(out_url)
        return (tensor, out_url, str(task["id"]))


class HotAPIHappyWanVideo:
    """Generate a video (T2V or I2V) using HappyWan via HotAPI."""

    @classmethod
    def INPUT_TYPES(cls) -> dict[str, Any]:
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "duration_seconds": (
                    "INT",
                    {"default": 5, "min": -1, "max": 45, "step": 1, "tooltip": "2-45s, or -1 for auto."},
                ),
                "resolution": (["480p", "720p", "1080p"], {"default": "720p"}),
                "ratio": (["adaptive", "16:9", "9:16", "1:1", "4:3", "3:4", "21:9"], {"default": "adaptive"}),
                "generate_audio": ("BOOLEAN", {"default": True}),
                "output_format": (["mp4", "mov"], {"default": "mp4"}),
            },
            "optional": {
                "image": ("IMAGE",),
                "image_url": ("STRING", {"default": "", "multiline": False}),
                "last_frame_url": ("STRING", {"default": "", "multiline": False}),
                "return_last_frame": ("BOOLEAN", {"default": False}),
                **_api_key_input(),
            },
        }

    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("video_url", "task_id")
    FUNCTION = "generate"
    CATEGORY = CATEGORY

    def generate(
        self,
        prompt: str,
        duration_seconds: int = 5,
        resolution: str = "720p",
        ratio: str = "adaptive",
        generate_audio: bool = True,
        output_format: str = "mp4",
        image: Any = None,
        image_url: str = "",
        last_frame_url: str = "",
        return_last_frame: bool = False,
        api_key: str = "",
    ) -> tuple[str, str]:
        if duration_seconds != -1 and not (2 <= duration_seconds <= 45):
            raise ValueError("duration_seconds must be 2-45 or -1 for auto.")
        client = HotAPIClient(api_key=api_key)
        payload: dict[str, Any] = {
            "prompt": prompt,
            "duration_seconds": int(duration_seconds),
            "resolution": resolution,
            "ratio": ratio,
            "generate_audio": bool(generate_audio),
            "output_format": output_format,
            "return_last_frame": bool(return_last_frame),
        }
        has_image = image is not None or bool((image_url or "").strip())
        if has_image:
            payload["image_url"] = _resolve_image_url(client, image=image, image_url=image_url)
            if (last_frame_url or "").strip():
                payload["last_frame_url"] = last_frame_url.strip()
            endpoint = "/v1/happywan-spicy/image-to-video"
        else:
            if not (prompt or "").strip():
                raise ValueError("prompt is required for HappyWan text-to-video.")
            endpoint = "/v1/happywan-spicy/text-to-video"
        task = client.submit_and_poll(endpoint, payload)
        return (extract_media_url(task), str(task["id"]))


class HotAPIMiniMaxH3Video:
    """Generate a video (T2V or I2V) using MiniMax H3 via HotAPI."""

    @classmethod
    def INPUT_TYPES(cls) -> dict[str, Any]:
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "duration_seconds": ("INT", {"default": 5, "min": 5, "max": 15, "step": 1}),
                "resolution": (["480p", "768p", "1080p", "2k", "4k"], {"default": "768p"}),
                "ratio": (["16:9", "9:16", "1:1"], {"default": "16:9"}),
            },
            "optional": {
                "image": ("IMAGE",),
                "image_url": ("STRING", {"default": "", "multiline": False}),
                "last_frame_url": ("STRING", {"default": "", "multiline": False}),
                "seed": ("INT", {"default": -1, "min": -1, "max": 2147483647}),
                **_api_key_input(),
            },
        }

    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("video_url", "task_id")
    FUNCTION = "generate"
    CATEGORY = CATEGORY

    def generate(
        self,
        prompt: str,
        duration_seconds: int = 5,
        resolution: str = "768p",
        ratio: str = "16:9",
        image: Any = None,
        image_url: str = "",
        last_frame_url: str = "",
        seed: int = -1,
        api_key: str = "",
    ) -> tuple[str, str]:
        if not (5 <= duration_seconds <= 15):
            raise ValueError("duration_seconds must be 5-15 for MiniMax H3.")
        client = HotAPIClient(api_key=api_key)
        payload: dict[str, Any] = {
            "prompt": prompt,
            "duration_seconds": int(duration_seconds),
            "resolution": resolution,
            "ratio": ratio,
        }
        has_image = image is not None or bool((image_url or "").strip())
        if has_image:
            payload["image_url"] = _resolve_image_url(client, image=image, image_url=image_url)
            if (last_frame_url or "").strip():
                payload["last_frame_url"] = last_frame_url.strip()
        if seed >= 0:
            payload["seed"] = int(seed)
        task = client.submit_and_poll("/v1/minimax-h3-spicy", payload)
        return (extract_media_url(task), str(task["id"]))


class HotAPIFlashVSRUpscale:
    """Upscale a 1-30s MP4/MOV video to 720p, 1080p, 2k, or 4k via FlashVSR."""

    @classmethod
    def INPUT_TYPES(cls) -> dict[str, Any]:
        return {
            "required": {
                "video_url": ("STRING", {"default": "", "multiline": False}),
                "resolution": (["720p", "1080p", "2k", "4k"], {"default": "4k"}),
            },
            "optional": {
                **_api_key_input(),
            },
        }

    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("video_url", "task_id")
    FUNCTION = "upscale"
    CATEGORY = CATEGORY

    def upscale(
        self,
        video_url: str,
        resolution: str = "4k",
        api_key: str = "",
    ) -> tuple[str, str]:
        cleaned = (video_url or "").strip()
        if not cleaned.startswith("https://"):
            raise ValueError("video_url must be a valid HTTPS URL (MP4/MOV, 1-30s, <= 100 MB).")
        client = HotAPIClient(api_key=api_key)
        task = client.submit_and_poll(
            "/v1/flashvsr-spicy",
            {"video_url": cleaned, "resolution": resolution},
        )
        return (extract_media_url(task), str(task["id"]))


class HotAPIGetBalance:
    """Check remaining USD balance and credits for a HotAPI key."""

    @classmethod
    def INPUT_TYPES(cls) -> dict[str, Any]:
        return {
            "required": {},
            "optional": {
                **_api_key_input(),
            },
        }

    RETURN_TYPES = ("FLOAT", "INT")
    RETURN_NAMES = ("balance_usd", "credits")
    FUNCTION = "check"
    CATEGORY = CATEGORY

    def check(self, api_key: str = "") -> tuple[float, int]:
        client = HotAPIClient(api_key=api_key)
        data = client.get_balance()
        return (float(data.get("remaining_usd", 0.0)), int(data.get("remaining_credits", 0)))


NODE_CLASS_MAPPINGS = {
    "HotAPISeedance26T2V": HotAPISeedance26T2V,
    "HotAPISeedance26I2V": HotAPISeedance26I2V,
    "HotAPIWan30Video": HotAPIWan30Video,
    "HotAPIWan27I2V": HotAPIWan27I2V,
    "HotAPIHappyWanVideo": HotAPIHappyWanVideo,
    "HotAPIMiniMaxH3Video": HotAPIMiniMaxH3Video,
    "HotAPISeedream55T2I": HotAPISeedream55T2I,
    "HotAPISeedream55Edit": HotAPISeedream55Edit,
    "HotAPIFlashVSRUpscale": HotAPIFlashVSRUpscale,
    "HotAPIGetBalance": HotAPIGetBalance,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "HotAPISeedance26T2V": "HotAPI Seedance 2.6 (Text to Video)",
    "HotAPISeedance26I2V": "HotAPI Seedance 2.6 (Image to Video)",
    "HotAPIWan30Video": "HotAPI Wan 3.0 (Video)",
    "HotAPIWan27I2V": "HotAPI Wan 2.7 (Image to Video)",
    "HotAPIHappyWanVideo": "HotAPI HappyWan (Video)",
    "HotAPIMiniMaxH3Video": "HotAPI MiniMax H3 (Video)",
    "HotAPISeedream55T2I": "HotAPI Seedream 5.5 (Text to Image)",
    "HotAPISeedream55Edit": "HotAPI Seedream 5.5 (Image Edit)",
    "HotAPIFlashVSRUpscale": "HotAPI FlashVSR (4K Upscale)",
    "HotAPIGetBalance": "HotAPI Get Balance",
}
