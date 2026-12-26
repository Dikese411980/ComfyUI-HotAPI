"""Unit tests for ComfyUI-HotAPI (no network or PyTorch required)."""

from __future__ import annotations

import importlib.util
import io
import os
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
from PIL import Image

PKG_DIR = Path(__file__).resolve().parent.parent

# Load scratch folder as a synthetic package `comfyui_hotapi`
pkg = types.ModuleType("comfyui_hotapi")
pkg.__path__ = [str(PKG_DIR)]
sys.modules["comfyui_hotapi"] = pkg

for mod_name in ("client", "nodes"):
    spec = importlib.util.spec_from_file_location(f"comfyui_hotapi.{mod_name}", PKG_DIR / f"{mod_name}.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"comfyui_hotapi.{mod_name}"] = mod
    spec.loader.exec_module(mod)

client_mod = sys.modules["comfyui_hotapi.client"]
nodes_mod = sys.modules["comfyui_hotapi.nodes"]


def _make_png_bytes() -> bytes:
    img = Image.new("RGB", (8, 8), color=(120, 60, 200))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


class TestClient(unittest.TestCase):
    def test_extract_media_url_variants(self):
        self.assertEqual(
            client_mod.extract_media_url({"id": "t1", "output": {"video_url": "https://cdn.example/a.mp4"}}),
            "https://cdn.example/a.mp4",
        )
        self.assertEqual(
            client_mod.extract_media_url({"id": "t2", "output": {"images": [{"url": "https://cdn.example/b.png"}]}}),
            "https://cdn.example/b.png",
        )
        self.assertEqual(
            client_mod.extract_media_url({"id": "t3", "output": {"nested": ["https://cdn.example/c.webp"]}}),
            "https://cdn.example/c.webp",
        )
        with self.assertRaises(RuntimeError):
            client_mod.extract_media_url({"id": "t4", "output": {}})

    def test_resolve_api_key(self):
        self.assertEqual(client_mod.resolve_api_key(" hk_live_abc "), "hk_live_abc")
        with mock.patch.dict(os.environ, {"HOTAPI_API_KEY": "hk_live_env"}, clear=False):
            self.assertEqual(client_mod.resolve_api_key(""), "hk_live_env")
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(ValueError):
                client_mod.resolve_api_key("")

    def test_submit_and_poll_success(self):
        fake_session = mock.Mock()
        post_resp = mock.Mock(status_code=202)
        post_resp.json.return_value = {"id": "task_123", "status": "queued"}
        poll1 = mock.Mock(status_code=200)
        poll1.json.return_value = {"id": "task_123", "status": "processing"}
        poll2 = mock.Mock(status_code=200)
        poll2.json.return_value = {
            "id": "task_123",
            "status": "succeeded",
            "output": {"video_url": "https://cdn.example/out.mp4"},
        }
        fake_session.post.return_value = post_resp
        fake_session.get.side_effect = [poll1, poll2]

        c = client_mod.HotAPIClient(api_key="hk_live_test", session=fake_session)
        task = c.submit_and_poll("/v1/seedance-2.6-spicy/text-to-video", {"prompt": "hi"}, poll_interval=0)
        self.assertEqual(task["status"], "succeeded")
        self.assertEqual(fake_session.get.call_count, 2)

    def test_submit_and_poll_failure(self):
        fake_session = mock.Mock()
        post_resp = mock.Mock(status_code=202)
        post_resp.json.return_value = {"id": "task_err", "status": "queued"}
        poll1 = mock.Mock(status_code=200)
        poll1.json.return_value = {
            "id": "task_err",
            "status": "failed",
            "error": {"code": "generation_failed", "message": "gateway timeout"},
        }
        fake_session.post.return_value = post_resp
        fake_session.get.return_value = poll1

        c = client_mod.HotAPIClient(api_key="hk_live_test", session=fake_session)
        with self.assertRaisesRegex(RuntimeError, "gateway timeout"):
            c.submit_and_poll("/v1/seedance-2.6-spicy/text-to-video", {"prompt": "hi"}, poll_interval=0)

    def test_tensor_roundtrip(self):
        arr = np.full((1, 8, 8, 3), 0.5, dtype=np.float32)
        png = client_mod.tensor_to_png_bytes(arr)
        self.assertTrue(png.startswith(b"\x89PNG"))
        out = client_mod.image_bytes_to_tensor(png)
        self.assertEqual(tuple(out.shape), (1, 8, 8, 3))


class TestNodes(unittest.TestCase):
    def test_mappings_complete(self):
        self.assertEqual(len(nodes_mod.NODE_CLASS_MAPPINGS), 10)
        self.assertEqual(set(nodes_mod.NODE_CLASS_MAPPINGS), set(nodes_mod.NODE_DISPLAY_NAME_MAPPINGS))
        for cls in nodes_mod.NODE_CLASS_MAPPINGS.values():
            it = cls.INPUT_TYPES()
            self.assertIn("required", it)
            self.assertTrue(isinstance(cls.RETURN_TYPES, tuple) and cls.RETURN_TYPES)
            self.assertTrue(hasattr(cls, cls.FUNCTION))

    def test_seedance_26_t2v(self):
        with mock.patch.object(nodes_mod.HotAPIClient, "submit_and_poll") as sp:
            sp.return_value = {"id": "t_s26", "status": "succeeded", "output": {"video_url": "https://cdn.example/v.mp4"}}
            node = nodes_mod.HotAPISeedance26T2V()
            vurl, tid = node.generate(prompt="sunset ocean", duration_seconds=6, resolution="1080p", ratio="16:9", generate_audio=True, seed=-1, api_key="hk_live_x")
            self.assertEqual((vurl, tid), ("https://cdn.example/v.mp4", "t_s26"))
            endpoint, payload = sp.call_args.args
            self.assertEqual(endpoint, "/v1/seedance-2.6-spicy/text-to-video")
            self.assertNotIn("seed", payload)

    def test_seedance_26_i2v_uploads_tensor(self):
        tensor = np.zeros((1, 4, 4, 3), dtype=np.float32)
        with (
            mock.patch.object(nodes_mod.HotAPIClient, "upload_image_tensor", return_value="https://cdn.example/up.png") as up,
            mock.patch.object(nodes_mod.HotAPIClient, "submit_and_poll") as sp,
        ):
            sp.return_value = {"id": "t_i2v", "status": "succeeded", "output": {"video_url": "https://cdn.example/v2.mp4"}}
            node = nodes_mod.HotAPISeedance26I2V()
            vurl, tid = node.generate(duration_seconds=5, image=tensor, prompt="pan right", api_key="hk_live_x")
            up.assert_called_once()
            self.assertEqual(vurl, "https://cdn.example/v2.mp4")
            self.assertEqual(sp.call_args.args[1]["image_url"], "https://cdn.example/up.png")

    def test_wan_30_t2v_and_i2v_routing(self):
        with mock.patch.object(nodes_mod.HotAPIClient, "submit_and_poll") as sp:
            sp.return_value = {"id": "t_w3", "status": "succeeded", "output": {"video_url": "https://cdn.example/w3.mp4"}}
            node = nodes_mod.HotAPIWan30Video()
            node.generate(prompt="drone shot", duration_seconds=5, resolution="720p", api_key="hk_live_x")
            self.assertEqual(sp.call_args.args[0], "/v1/w3.0-spicy/text-to-video")
            node.generate(prompt="move", duration_seconds=5, resolution="720p", image_url="https://cdn.example/a.png", api_key="hk_live_x")
            self.assertEqual(sp.call_args.args[0], "/v1/w3.0-spicy/image-to-video")

    def test_wan_27_i2v(self):
        with mock.patch.object(nodes_mod.HotAPIClient, "submit_and_poll") as sp:
            sp.return_value = {"id": "t_w27", "status": "succeeded", "output": {"video_url": "https://cdn.example/w27.mp4"}}
            node = nodes_mod.HotAPIWan27I2V()
            vurl, tid = node.generate(prompt="smile", image_url="https://cdn.example/s.png", duration_seconds=4, resolution="1080p", api_key="hk_live_x")
            self.assertEqual((vurl, tid), ("https://cdn.example/w27.mp4", "t_w27"))
            self.assertEqual(sp.call_args.args[0], "/v1/wan-2.7-spicy")

    def test_seedream_55_t2i_and_edit(self):
        png = _make_png_bytes()
        with (
            mock.patch.object(nodes_mod.HotAPIClient, "submit_and_poll") as sp,
            mock.patch("comfyui_hotapi.nodes.download_image_as_tensor", return_value=client_mod.image_bytes_to_tensor(png)),
        ):
            sp.return_value = {"id": "t_sr", "status": "succeeded", "output": {"image_url": "https://cdn.example/img.png"}}
            t2i = nodes_mod.HotAPISeedream55T2I()
            img, url, tid = t2i.generate(prompt="alpine lake", size="2K", aspect_ratio="auto", output_format="png", api_key="hk_live_x")
            self.assertEqual(tuple(img.shape), (1, 8, 8, 3))
            self.assertEqual(url, "https://cdn.example/img.png")
            self.assertNotIn("aspect_ratio", sp.call_args.args[1])

            edit = nodes_mod.HotAPISeedream55Edit()
            img2, url2, tid2 = edit.generate(
                prompt="sunset lighting",
                image_url="https://cdn.example/src.png",
                aspect_ratio="16:9",
                background="transparent",
                api_key="hk_live_x",
            )
            self.assertEqual(tuple(img2.shape), (1, 8, 8, 3))
            self.assertEqual(sp.call_args.args[1]["image"], "https://cdn.example/src.png")
            self.assertEqual(sp.call_args.args[1]["aspect_ratio"], "16:9")
            self.assertEqual(sp.call_args.args[1]["background"], "transparent")

            with self.assertRaises(ValueError):
                t2i.generate(prompt="x", output_format="jpeg", background="transparent", api_key="hk_live_x")

    def test_happywan_t2v_and_i2v(self):
        with mock.patch.object(nodes_mod.HotAPIClient, "submit_and_poll") as sp:
            sp.return_value = {"id": "t_hw", "status": "succeeded", "output": {"video_url": "https://cdn.example/hw.mp4"}}
            node = nodes_mod.HotAPIHappyWanVideo()
            node.generate(prompt="lantern over water", duration_seconds=5, resolution="720p", api_key="hk_live_x")
            self.assertEqual(sp.call_args.args[0], "/v1/happywan-spicy/text-to-video")
            node.generate(prompt="animate", duration_seconds=6, image_url="https://cdn.example/a.png", api_key="hk_live_x")
            self.assertEqual(sp.call_args.args[0], "/v1/happywan-spicy/image-to-video")

    def test_minimax_h3_video(self):
        with mock.patch.object(nodes_mod.HotAPIClient, "submit_and_poll") as sp:
            sp.return_value = {"id": "t_h3", "status": "succeeded", "output": {"video_url": "https://cdn.example/h3.mp4"}}
            node = nodes_mod.HotAPIMiniMaxH3Video()
            vurl, tid = node.generate(prompt="slow pan", duration_seconds=5, resolution="1080p", ratio="16:9", api_key="hk_live_x")
            self.assertEqual((vurl, tid), ("https://cdn.example/h3.mp4", "t_h3"))
            self.assertEqual(sp.call_args.args[0], "/v1/minimax-h3-spicy")

    def test_flashvsr_upscale(self):
        with mock.patch.object(nodes_mod.HotAPIClient, "submit_and_poll") as sp:
            sp.return_value = {"id": "t_vsr", "status": "succeeded", "output": {"video_url": "https://cdn.example/4k.mp4"}}
            node = nodes_mod.HotAPIFlashVSRUpscale()
            vurl, tid = node.upscale(video_url="https://cdn.example/draft.mp4", resolution="4k", api_key="hk_live_x")
            self.assertEqual((vurl, tid), ("https://cdn.example/4k.mp4", "t_vsr"))
            self.assertEqual(sp.call_args.args[0], "/v1/flashvsr-spicy")
            with self.assertRaises(ValueError):
                node.upscale(video_url="http://insecure.example/draft.mp4", api_key="hk_live_x")

    def test_get_balance(self):
        with mock.patch.object(
            nodes_mod.HotAPIClient,
            "get_balance",
            return_value={"remaining_usd": 12.34, "remaining_credits": 12340},
        ):
            node = nodes_mod.HotAPIGetBalance()
            self.assertEqual(node.check(api_key="hk_live_x"), (12.34, 12340))


if __name__ == "__main__":
    unittest.main()
