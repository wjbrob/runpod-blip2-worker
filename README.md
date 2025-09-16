# BLIP-2 RunPod Serverless Worker

This RunPod serverless worker uses BLIP-2 (Salesforce/blip2-opt-2.7b) to generate metadata for stock photography images.

## Features

- **Automatic Metadata Generation**:
  - Titles
  - Descriptions
  - Keywords (up to 50)
  - Categories
  - Mood/Style/Composition analysis
  - Technical details (dimensions, orientation)

- **Platform-Specific Formatting**:
  - Shutterstock (200 char title, 7-50 keywords)
  - Adobe Stock (255 char title, 5-50 keywords)
  - Getty Images (150 char title, 5-30 keywords)
  - Alamy (150 char title, 5-50 keywords, supertags)

## Setup Instructions

### 1. Create GitHub Repository

```bash
# Create new repository on GitHub
# Repository name: runpod-blip2-worker

# Clone locally
git clone https://github.com/wjbrob/runpod-blip2-worker.git
cd runpod-blip2-worker

# Copy these files
cp /root/stockmix/runpod-workers/blip2-worker/* .

# Commit and push
git add .
git commit -m "Initial BLIP-2 RunPod worker setup"
git push origin main
```

### 2. RunPod Setup

1. **Create RunPod Account**: https://www.runpod.io/

2. **Add Credits**: $20-50 for testing

3. **Create Serverless Endpoint**:
   - Go to Serverless → Endpoints
   - Click "New Endpoint"
   - Select "Custom Worker"
   - Container Image Source: GitHub
   - Repository: `wjbrob/runpod-blip2-worker`
   - Branch: `main`
   - GPU Type: RTX 4090 or A40 (24GB VRAM minimum)
   - Max Workers: 3
   - Idle Timeout: 5 seconds
   - Click "Create"

4. **Get Endpoint ID and API Key**:
   - Copy Endpoint ID from the endpoint page
   - Go to Settings → API Keys
   - Create new API key

### 3. Environment Variables

Add to your `.env` file:

```bash
RUNPOD_API_KEY=your_api_key_here
RUNPOD_ENDPOINT_ID=your_endpoint_id_here
RUNPOD_WEBHOOK_SECRET=optional_webhook_secret
```

## API Usage

### Request Format

```python
import requests
import base64
import json

# Your RunPod endpoint URL
url = f"https://api.runpod.ai/v2/{endpoint_id}/runsync"

# Prepare image
with open("image.jpg", "rb") as f:
    image_base64 = base64.b64encode(f.read()).decode()

# Request payload
payload = {
    "input": {
        "image_base64": image_base64,
        "platforms": ["shutterstock", "adobe_stock", "getty_images"],
        "options": {
            "generate_keywords": True,
            "max_keywords": 50,
            "language": "en"
        }
    }
}

# Headers
headers = {
    "Authorization": f"Bearer {runpod_api_key}",
    "Content-Type": "application/json"
}

# Send request
response = requests.post(url, json=payload, headers=headers)
result = response.json()
```

### Response Format

```json
{
    "status": "success",
    "metadata": {
        "title": "Modern office workspace with laptop",
        "description": "A clean modern office desk setup featuring a laptop computer...",
        "keywords": ["office", "workspace", "laptop", "modern", "desk", ...],
        "category": "Business/Office",
        "mood": "Professional",
        "style": "Contemporary",
        "usage": "Business presentations, website headers, marketing materials",
        "subject": "Office workspace",
        "setting": "Indoor office environment",
        "colors": "White, gray, blue",
        "composition": "Centered, rule of thirds"
    },
    "platform_specific": {
        "shutterstock": {
            "title": "Modern office workspace with laptop",
            "description": "A clean modern office desk setup...",
            "keywords": ["office", "workspace", ...],
            "categories": ["Business/Office"]
        },
        "adobe_stock": {
            "title": "Modern office workspace with laptop computer",
            "description": "A clean modern office desk setup featuring...",
            "keywords": ["office", "workspace", "laptop", ...],
            "category": "Business/Office"
        }
    },
    "technical_info": {
        "width": 1920,
        "height": 1080,
        "aspect_ratio": "1920:1080",
        "orientation": "landscape"
    }
}
```

## Testing

### Local Testing

```python
# test_local.py
from handler import handler
import base64

# Load test image
with open("test_image.jpg", "rb") as f:
    image_base64 = base64.b64encode(f.read()).decode()

# Test job
job = {
    "input": {
        "image_base64": image_base64,
        "platforms": ["shutterstock", "adobe_stock"]
    }
}

# Run handler
result = handler(job)
print(json.dumps(result, indent=2))
```

### RunPod Testing

```bash
# Test with curl
curl -X POST https://api.runpod.ai/v2/${ENDPOINT_ID}/runsync \
  -H "Authorization: Bearer ${RUNPOD_API_KEY}" \
  -H "Content-Type: application/json" \
  -d '{
    "input": {
      "image_url": "https://example.com/test-image.jpg",
      "platforms": ["shutterstock"]
    }
  }'
```

## Performance

- **Cold Start**: 15-20 seconds (model loading)
- **Warm Processing**: 2-3 seconds per image
- **GPU Memory**: ~15GB (24GB GPU recommended)
- **Batch Size**: 1 image at a time
- **Concurrency**: 3 workers max recommended

## Cost Estimation

- **RTX 4090**: ~$0.44/hour
- **Processing Time**: ~3 seconds/image
- **Cost per Image**: ~$0.0004
- **1000 Images**: ~$0.40
- **10,000 Images**: ~$4.00

## Monitoring

Check your RunPod dashboard for:
- Request count
- Error rate
- Average processing time
- GPU utilization
- Cost tracking

## Troubleshooting

### Common Issues

1. **Out of Memory**:
   - Use GPU with 24GB+ VRAM
   - Reduce batch size to 1

2. **Slow Cold Starts**:
   - Pre-download model in Dockerfile
   - Keep workers warm with periodic requests

3. **Timeout Errors**:
   - Increase timeout in RunPod settings
   - Use async endpoint instead of sync

4. **Model Loading Fails**:
   - Check Hugging Face is accessible
   - Verify model name is correct
   - Check GPU has sufficient memory

## Updates

To update the worker:

```bash
# Make changes locally
# Commit and push to GitHub
git add .
git commit -m "Update handler logic"
git push origin main

# RunPod will automatically rebuild and deploy
```

## Support

- RunPod Docs: https://docs.runpod.io/
- BLIP-2 Model: https://huggingface.co/Salesforce/blip2-opt-2.7b
- Issues: https://github.com/wjbrob/runpod-blip2-worker/issues