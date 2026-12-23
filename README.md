# ComfyUI-HotAPI

Official-style ComfyUI custom nodes for [HotAPI](https://hotapi.ai) — a unified, pay-as-you-go REST API gateway for AI video and image generation (**Seedance 2.6**, **Wan 2.7 / 3.0**, **Seedream 5.5**).

No monthly subscriptions, transparent per-second / per-image billing, and 100% automatic refunds on failed tasks.

## Features

- **7 ready-to-use nodes** under the `HotAPI` category
- **Automatic image upload** from ComfyUI `IMAGE` tensors via `/v1/uploads` (or pass an HTTPS `image_url` directly)
- **Async task polling** with terminal error reporting
- **Env var or node-level key** (`HOTAPI_API_KEY` supported)

## Nodes

| Node | Display Name | Endpoint | Outputs |
|---|---|---|---|
| `HotAPISeedance26T2V` | HotAPI Seedance 2.6 (Text to Video) | `POST /v1/seedance-2.6-spicy/text-to-video` | `video_url`, `task_id` |
| `HotAPISeedance26I2V` | HotAPI Seedance 2.6 (Image to Video) | `POST /v1/seedance-2.6-spicy/image-to-video` | `video_url`, `task_id` |
| `HotAPIWan30Video` | HotAPI Wan 3.0 (Video) | `POST /v1/w3.0-spicy/{text,image}-to-video` | `video_url`, `task_id` |
| `HotAPIWan27I2V` | HotAPI Wan 2.7 (Image to Video) | `POST /v1/wan-2.7-spicy` | `video_url`, `task_id` |
| `HotAPISeedream55T2I` | HotAPI Seedream 5.5 (Text to Image) | `POST /v1/seedream-5.5-spicy/text-to-image` | `IMAGE`, `image_url`, `task_id` |
| `HotAPISeedream55Edit` | HotAPI Seedream 5.5 (Image Edit) | `POST /v1/seedream-5.5-spicy/image-edit` | `IMAGE`, `image_url`, `task_id` |
| `HotAPIGetBalance` | HotAPI Get Balance | `GET /v1/balance` | `balance_usd`, `credits` |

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

- Getting Started: [hotapi.ai/en/docs/getting-started](https://hotapi.ai/en/docs/getting-started)
- Pricing: [hotapi.ai/en/pricing](https://hotapi.ai/en/pricing)
- Models: [Seedance 2.6](https://hotapi.ai/en/models/seedance-2.6-spicy) · [Wan 3.0](https://hotapi.ai/en/models/w3.0-spicy) · [Wan 2.7](https://hotapi.ai/en/models/wan-2.7-spicy) · [Seedream 5.5](https://hotapi.ai/en/models/seedream-5.5-spicy)
- Live Examples & Estimator: [dikese411980.github.io/hotapi-examples](https://dikese411980.github.io/hotapi-examples/)

## License

MIT — see [LICENSE](LICENSE).
