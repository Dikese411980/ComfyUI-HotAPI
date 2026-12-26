# ComfyUI-HotAPI

Official ComfyUI custom nodes for [HotAPI](https://hotapi.ai/en) — an **uncensored AI video and image API** with **no arbitrary safety refusals** (strict 18+, no-CSAM, and no-NCII red lines only).

- **Flagship live models** — full unrestricted **Seedance 2.6**, **Wan 3.0**, **Wan 2.7**, **HappyWan**, **MiniMax H3**, **Seedream 5.5** (native 4K transparent RGBA PNGs), and **FlashVSR** 4K super-resolution.
- **100% automatic failed-task refund** (zero refusal charges), pay-as-you-go (`1,000 credits = $1`), no monthly subscriptions.
- **Quote-before-spend** — check exact USD and credit costs with `hotapi quote <model>` (`hotapi-cli`, zero API key required) before running batches.

[ComfyUI Integration Guide](https://hotapi.ai/en/integrations/comfyui) · [Model Catalog](https://hotapi.ai/en/models) · [Trust Center](https://hotapi.ai/en/trust) · [Live Status](https://hotapi.ai/en/status) · [Pricing](https://hotapi.ai/en/pricing)

## Features

- **10 ready-to-use nodes** under the `HotAPI` category
- **3 importable example workflows** in [`example_workflows/`](example_workflows/)
- **Automatic image upload** from ComfyUI `IMAGE` tensors via `/v1/uploads` (or pass an HTTPS `image_url` directly)
- **Native 4K RGBA transparent PNGs** via `background="transparent"` on Seedream 5.5 nodes
- **Async task polling** with terminal error reporting
- **Env var or node-level key** (`HOTAPI_API_KEY` supported)

## Nodes

| Node | Display Name | Endpoint | Outputs |
|---|---|---|---|
| `HotAPISeedance26T2V` | HotAPI Seedance 2.6 (Text to Video) | `POST /v1/seedance-2.6-spicy/text-to-video` | `video_url`, `task_id` |
| `HotAPISeedance26I2V` | HotAPI Seedance 2.6 (Image to Video) | `POST /v1/seedance-2.6-spicy/image-to-video` | `video_url`, `task_id` |
| `HotAPIWan30Video` | HotAPI Wan 3.0 (Video) | `POST /v1/w3.0-spicy/{text,image}-to-video` | `video_url`, `task_id` |
| `HotAPIWan27I2V` | HotAPI Wan 2.7 (Image to Video) | `POST /v1/wan-2.7-spicy` | `video_url`, `task_id` |
| `HotAPIHappyWanVideo` | HotAPI HappyWan (Video) | `POST /v1/happywan-spicy/{text,image}-to-video` | `video_url`, `task_id` |
| `HotAPIMiniMaxH3Video` | HotAPI MiniMax H3 (Video) | `POST /v1/minimax-h3-spicy` | `video_url`, `task_id` |
| `HotAPISeedream55T2I` | HotAPI Seedream 5.5 (Text to Image) | `POST /v1/seedream-5.5-spicy/text-to-image` | `IMAGE`, `image_url`, `task_id` |
| `HotAPISeedream55Edit` | HotAPI Seedream 5.5 (Image Edit) | `POST /v1/seedream-5.5-spicy/image-edit` | `IMAGE`, `image_url`, `task_id` |
| `HotAPIFlashVSRUpscale` | HotAPI FlashVSR (4K Upscale) | `POST /v1/flashvsr-spicy` | `video_url`, `task_id` |
| `HotAPIGetBalance` | HotAPI Get Balance | `GET /v1/balance` | `balance_usd`, `credits` |

## Example Workflows

Drag any JSON file from [`example_workflows/`](example_workflows/) directly onto the ComfyUI canvas:

- [`seedance-2.6-i2v.json`](example_workflows/seedance-2.6-i2v.json) — `LoadImage` → `HotAPISeedance26I2V` (1080p, native audio)
- [`seedream-5.5-4k-edit.json`](example_workflows/seedream-5.5-4k-edit.json) — `LoadImage` → `HotAPISeedream55Edit` (4K transparent RGBA PNG) → `SaveImage`
- [`wan-3.0-flashvsr-4k.json`](example_workflows/wan-3.0-flashvsr-4k.json) — `HotAPIWan30Video` (720p draft) → `HotAPIFlashVSRUpscale` (4K output with original audio)

## Installation

### Via Comfy CLI / ComfyUI-Manager

```bash
comfy node registry-install comfyui-hotapi
```

### Manual Installation

```bash
cd ComfyUI/custom_nodes
git clone https://github.com/Dikese411980/ComfyUI-HotAPI.git
pip install -r ComfyUI-HotAPI/requirements.txt
```

Restart ComfyUI after installing.

## Authentication

1. Create an API key at [hotapi.ai/dashboard/api-keys](https://hotapi.ai/dashboard/api-keys).
2. Either set `HOTAPI_API_KEY` in the environment before launching ComfyUI:

```bash
export HOTAPI_API_KEY="hk_live_..."
```

or paste your key into the optional `api_key` input on any HotAPI node.

## Documentation & Links

- ComfyUI Guide: [hotapi.ai/en/integrations/comfyui](https://hotapi.ai/en/integrations/comfyui)
- Trust Center: [hotapi.ai/en/trust](https://hotapi.ai/en/trust)
- Live Status: [hotapi.ai/en/status](https://hotapi.ai/en/status)
- Getting Started: [hotapi.ai/en/docs/getting-started](https://hotapi.ai/en/docs/getting-started)
- Pricing: [hotapi.ai/en/pricing](https://hotapi.ai/en/pricing)
- Models: [Seedance 2.6](https://hotapi.ai/en/models/seedance-2.6-spicy) · [Wan 3.0](https://hotapi.ai/en/models/w3.0-spicy) · [HappyWan](https://hotapi.ai/en/models/happywan-spicy) · [MiniMax H3](https://hotapi.ai/en/models/minimax-h3-spicy) · [Seedream 5.5](https://hotapi.ai/en/models/seedream-5.5-spicy) · [FlashVSR](https://hotapi.ai/en/models/flashvsr-spicy)
- Live Examples & Estimator: [dikese411980.github.io/hotapi-examples](https://dikese411980.github.io/hotapi-examples/)

## License

MIT — see [LICENSE](LICENSE).
