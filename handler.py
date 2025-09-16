"""
RunPod Serverless Worker for BLIP-2 Image Analysis
Generates titles, descriptions, keywords, and categories for stock images
"""

import runpod
from transformers import Blip2Processor, Blip2ForConditionalGeneration
from PIL import Image
import requests
import base64
from io import BytesIO
import torch
import logging
import json
from typing import Dict, List, Any

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize model (this loads once when worker starts)
logger.info("Initializing BLIP-2 model...")
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
logger.info(f"Using device: {device}")

try:
    processor = Blip2Processor.from_pretrained("Salesforce/blip2-opt-2.7b")
    model = Blip2ForConditionalGeneration.from_pretrained(
        "Salesforce/blip2-opt-2.7b",
        torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
        device_map="auto"
    )
    logger.info("BLIP-2 model loaded successfully")
except Exception as e:
    logger.error(f"Failed to load model: {e}")
    raise

def process_image(image: Image.Image, prompts: Dict[str, str]) -> Dict[str, Any]:
    """
    Process image with BLIP-2 using various prompts
    """
    results = {}

    try:
        # Generate general description
        inputs = processor(image, return_tensors="pt").to(device)
        out = model.generate(**inputs, max_length=100, num_beams=5, temperature=0.7)
        results['description'] = processor.decode(out[0], skip_special_tokens=True)

        # Process custom prompts
        for key, prompt in prompts.items():
            inputs = processor(image, text=prompt, return_tensors="pt").to(device)
            out = model.generate(
                **inputs,
                max_length=50 if key != 'keywords' else 100,
                num_beams=3,
                temperature=0.5
            )
            results[key] = processor.decode(out[0], skip_special_tokens=True)

    except Exception as e:
        logger.error(f"Error processing image: {e}")
        raise

    return results

def generate_stock_metadata(image: Image.Image) -> Dict[str, Any]:
    """
    Generate comprehensive metadata for stock photography
    """

    # Define prompts for different metadata fields
    prompts = {
        'title': "A short, descriptive title for this stock photo:",
        'category': "Question: What stock photo category does this belong to? Answer:",
        'keywords': "List relevant keywords for this stock photo, separated by commas:",
        'mood': "The mood or emotion conveyed in this image is:",
        'style': "The photographic style of this image is:",
        'usage': "This image would be useful for:",
        'subject': "The main subject of this photograph is:",
        'setting': "This photo was taken in a:",
        'colors': "The dominant colors in this image are:",
        'composition': "The composition style of this photo is:"
    }

    # Get base description and prompted responses
    metadata = process_image(image, prompts)

    # Post-process keywords
    if 'keywords' in metadata:
        # Clean and split keywords
        keywords_raw = metadata['keywords'].replace(':', '').strip()
        keywords = [k.strip() for k in keywords_raw.split(',') if k.strip()]
        metadata['keywords'] = keywords[:50]  # Limit to 50 keywords

    # Add technical metadata
    metadata['technical'] = {
        'width': image.width,
        'height': image.height,
        'aspect_ratio': f"{image.width}:{image.height}",
        'orientation': 'landscape' if image.width > image.height else 'portrait' if image.height > image.width else 'square'
    }

    # Clean up responses
    for key in metadata:
        if isinstance(metadata[key], str):
            # Remove prompt echoes if present
            for prompt_key, prompt_text in prompts.items():
                if key == prompt_key:
                    metadata[key] = metadata[key].replace(prompt_text, '').strip()

    return metadata

def handler(job):
    """
    Handler function for RunPod serverless

    Expected input format:
    {
        "input": {
            "image_base64": "base64_string" OR "image_url": "http://...",
            "platforms": ["shutterstock", "adobe_stock"],  # Optional
            "options": {
                "generate_keywords": true,
                "max_keywords": 50,
                "language": "en"
            }
        }
    }
    """
    try:
        job_input = job.get("input", {})
        logger.info(f"Processing job with input keys: {job_input.keys()}")

        # Get image from base64 or URL
        image = None
        if "image_base64" in job_input:
            logger.info("Loading image from base64")
            image_data = base64.b64decode(job_input["image_base64"])
            image = Image.open(BytesIO(image_data)).convert('RGB')
        elif "image_url" in job_input:
            logger.info(f"Loading image from URL: {job_input['image_url']}")
            response = requests.get(job_input["image_url"], stream=True, timeout=30)
            image = Image.open(response.raw).convert('RGB')
        else:
            return {"error": "No image provided. Use 'image_base64' or 'image_url'"}

        # Get options
        options = job_input.get("options", {})
        platforms = job_input.get("platforms", ["shutterstock", "adobe_stock"])

        # Generate metadata
        logger.info("Generating stock metadata...")
        metadata = generate_stock_metadata(image)

        # Format for specific platforms if requested
        platform_metadata = {}
        for platform in platforms:
            if platform == "shutterstock":
                platform_metadata[platform] = {
                    "title": metadata.get('title', '')[:200],  # 200 char limit
                    "description": metadata.get('description', '')[:200],
                    "keywords": metadata.get('keywords', [])[:50],  # 7-50 keywords
                    "categories": [metadata.get('category', 'General')]
                }
            elif platform == "adobe_stock":
                platform_metadata[platform] = {
                    "title": metadata.get('title', '')[:255],  # 255 char limit
                    "description": metadata.get('description', '')[:5000],
                    "keywords": metadata.get('keywords', [])[:50],  # 5-50 keywords
                    "category": metadata.get('category', 'General')
                }
            elif platform == "getty_images":
                platform_metadata[platform] = {
                    "title": metadata.get('title', '')[:150],  # 150 char limit
                    "description": metadata.get('description', '')[:2000],
                    "keywords": metadata.get('keywords', [])[:30],  # 5-30 keywords
                    "category": metadata.get('category', 'General')
                }
            elif platform == "alamy":
                platform_metadata[platform] = {
                    "title": metadata.get('title', '')[:150],
                    "description": metadata.get('description', '')[:300],
                    "keywords": metadata.get('keywords', [])[:50],  # 5-50 keywords
                    "supertags": metadata.get('keywords', [])[:10]  # Top 10 as supertags
                }

        # Build response
        result = {
            "status": "success",
            "metadata": metadata,
            "platform_specific": platform_metadata,
            "technical_info": metadata.get('technical', {}),
            "model": "Salesforce/blip2-opt-2.7b",
            "device": str(device)
        }

        logger.info("Job completed successfully")
        return result

    except Exception as e:
        logger.error(f"Job failed with error: {str(e)}")
        return {
            "status": "error",
            "error": str(e),
            "error_type": type(e).__name__
        }

# Start the RunPod serverless worker
logger.info("Starting RunPod serverless worker...")
runpod.serverless.start({"handler": handler})