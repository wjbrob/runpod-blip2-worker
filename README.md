# BLIP-2 stock-photo metadata worker for RunPod Serverless

<p>
  <img src="https://img.shields.io/badge/RunPod-serverless-673AB7?style=flat-square" alt="RunPod serverless">
  <img src="https://img.shields.io/badge/model-BLIP--2_OPT--2.7b-orange?style=flat-square" alt="BLIP-2">
  <img src="https://img.shields.io/badge/Python-3-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/license-MIT-green?style=flat-square" alt="MIT">
</p>

Send a photo, get back a **title, description, keywords and category**, already trimmed to the limits of
**Shutterstock, Adobe Stock, Getty Images and Alamy**. It runs
[BLIP-2 (`Salesforce/blip2-opt-2.7b`)](https://huggingface.co/Salesforce/blip2-opt-2.7b) on RunPod Serverless,
scales to zero when idle, and bakes the weights into the image for fast cold starts.

## What you get

- **Generated fields:** `title`, `description`, `keywords` (≤ 50), `category`, `mood`, `style`, `usage`,
  `subject`, `setting`, `colors`, `composition`
- **Technical info:** width, height, aspect ratio, orientation
- **Per-platform output** with each site's limits applied:

| Platform | Title limit | Keywords |
|---|---|---|
| `shutterstock` | 200 chars | up to 50 |
| `adobe_stock` | 255 chars | up to 50 |
| `getty_images` | 150 chars | up to 30 |
| `alamy` | 150 chars | up to 50, plus the top 10 as *supertags* |

## Request

```json
{
  "input": {
    "image_base64": "<base64 image>",
    "platforms": ["shutterstock", "adobe_stock"]
  }
}
```

- Provide either `image_base64` **or** `image_url`.
- `platforms` is optional and defaults to `["shutterstock", "adobe_stock"]`.

## Response (abridged)

```json
{
  "status": "success",
  "metadata": {
    "title": "Modern office workspace with laptop",
    "description": "a desk with a laptop and a cup of coffee",
    "keywords": ["office", "workspace", "laptop", "desk"],
    "category": "Business",
    "technical": {"width": 1920, "height": 1080, "aspect_ratio": "1920:1080", "orientation": "landscape"}
  },
  "platform_specific": { "shutterstock": { "title": "…", "keywords": ["…"], "categories": ["Business"] } },
  "technical_info": { "width": 1920, "height": 1080, "orientation": "landscape" },
  "model": "Salesforce/blip2-opt-2.7b"
}
```

On failure: `{"status": "error", "error": "<message>", "error_type": "<ExceptionName>"}`.

## Call it

```python
import base64, requests

ENDPOINT_ID, API_KEY = "your-endpoint-id", "your-runpod-api-key"

with open("photo.jpg", "rb") as f:
    payload = {"input": {"image_base64": base64.b64encode(f.read()).decode(),
                         "platforms": ["shutterstock", "adobe_stock", "getty_images", "alamy"]}}

r = requests.post(f"https://api.runpod.ai/v2/{ENDPOINT_ID}/runsync",
                  json=payload, headers={"Authorization": f"Bearer {API_KEY}"}, timeout=120)
print(r.json()["output"]["platform_specific"])
```

## Deploy

1. Fork this repo.
2. In the [RunPod console](https://www.runpod.io/console/serverless), go to **New Endpoint → GitHub repo** and pick your fork. The `Dockerfile` downloads the model weights at build time.
3. Suggested settings: a 24 GB GPU (RTX 4090 / A5000 / A40; the model needs about 15 GB), **min workers 0**, idle timeout ~5 s.
4. Copy the **Endpoint ID**, and create an **API key** under *Settings → API Keys*.

## Test locally

Needs a CUDA GPU with about 16 GB, or a lot of patience on CPU:

```bash
pip install -r requirements.txt
python test_local.py     # base64, URL, minimal-input and error-handling cases
```

## Caveats

- BLIP-2 captions are good first drafts, but **review them before submitting** to a stock agency. Keywords especially
  can be generic or repeated.
- Processes one image per request. Run several workers for throughput.

## License

MIT, see [LICENSE](LICENSE). The BLIP-2 model is distributed by Salesforce under its own licence, so check the
[model card](https://huggingface.co/Salesforce/blip2-opt-2.7b) for your use case.
