#!/usr/bin/env python3
"""
Local test script for BLIP-2 handler
Tests the handler without deploying to RunPod
"""

import json
import base64
from pathlib import Path
import sys
from PIL import Image
import numpy as np

# Import handler
from handler import handler

def create_test_image(output_path="test_image.jpg"):
    """Create a test image if none exists"""
    # Create a simple test image with some patterns
    img_array = np.zeros((768, 1024, 3), dtype=np.uint8)

    # Add gradient
    for i in range(768):
        img_array[i, :, 0] = int(255 * (i / 768))  # Red gradient
        img_array[i, :, 1] = 100  # Green constant
        img_array[i, :, 2] = int(255 * (1 - i / 768))  # Blue inverse gradient

    # Add some rectangles to simulate objects
    img_array[100:300, 100:400] = [255, 255, 0]  # Yellow rectangle
    img_array[400:600, 600:900] = [0, 255, 255]  # Cyan rectangle

    # Save image
    img = Image.fromarray(img_array)
    img.save(output_path)
    print(f"Created test image: {output_path}")
    return output_path

def test_base64_input():
    """Test handler with base64 encoded image"""
    print("=" * 60)
    print("Testing with Base64 Input")
    print("=" * 60)

    # Create or use existing test image
    image_path = "test_image.jpg"
    if not Path(image_path).exists():
        image_path = create_test_image()

    # Encode image to base64
    with open(image_path, "rb") as f:
        image_base64 = base64.b64encode(f.read()).decode('utf-8')

    # Create job
    job = {
        "input": {
            "image_base64": image_base64,
            "platforms": ["shutterstock", "adobe_stock", "getty_images", "alamy"],
            "options": {
                "generate_keywords": True,
                "max_keywords": 50,
                "language": "en"
            }
        }
    }

    # Run handler
    print("Processing image...")
    result = handler(job)

    # Display results
    print("\nResults:")
    print(json.dumps(result, indent=2))

    return result

def test_url_input():
    """Test handler with URL input"""
    print("\n" + "=" * 60)
    print("Testing with URL Input")
    print("=" * 60)

    # Use a sample image URL
    job = {
        "input": {
            "image_url": "https://images.unsplash.com/photo-1486312338219-ce68d2c6f44d?w=800",
            "platforms": ["shutterstock", "adobe_stock"],
            "options": {
                "generate_keywords": True
            }
        }
    }

    # Run handler
    print("Processing image from URL...")
    result = handler(job)

    # Display results
    print("\nResults:")
    print(json.dumps(result, indent=2))

    return result

def test_minimal_input():
    """Test handler with minimal input"""
    print("\n" + "=" * 60)
    print("Testing with Minimal Input")
    print("=" * 60)

    # Create test image
    image_path = "test_image.jpg"
    if not Path(image_path).exists():
        image_path = create_test_image()

    with open(image_path, "rb") as f:
        image_base64 = base64.b64encode(f.read()).decode('utf-8')

    # Minimal job - just image, no options
    job = {
        "input": {
            "image_base64": image_base64
        }
    }

    # Run handler
    print("Processing with minimal input...")
    result = handler(job)

    # Display results
    print("\nResults:")
    print(json.dumps(result, indent=2))

    return result

def test_error_handling():
    """Test error handling"""
    print("\n" + "=" * 60)
    print("Testing Error Handling")
    print("=" * 60)

    # Test with no image
    print("\n1. Testing with no image...")
    job = {"input": {}}
    result = handler(job)
    print(f"Result: {result}")

    # Test with invalid base64
    print("\n2. Testing with invalid base64...")
    job = {"input": {"image_base64": "invalid_base64_string"}}
    result = handler(job)
    print(f"Result: {result}")

    # Test with invalid URL
    print("\n3. Testing with invalid URL...")
    job = {"input": {"image_url": "http://invalid-url-that-doesnt-exist.com/image.jpg"}}
    result = handler(job)
    print(f"Result: {result}")

def validate_results(result):
    """Validate the structure of results"""
    print("\n" + "=" * 60)
    print("Validating Results Structure")
    print("=" * 60)

    required_fields = ["status", "metadata"]
    for field in required_fields:
        if field in result:
            print(f"✅ {field}: Present")
        else:
            print(f"❌ {field}: Missing")

    if "metadata" in result:
        metadata_fields = ["title", "description", "keywords", "category"]
        for field in metadata_fields:
            if field in result["metadata"]:
                print(f"  ✅ metadata.{field}: Present")
            else:
                print(f"  ❌ metadata.{field}: Missing")

    if "platform_specific" in result:
        print(f"✅ Platform-specific metadata: {list(result['platform_specific'].keys())}")

    if "technical_info" in result:
        print(f"✅ Technical info: {result['technical_info']}")

def main():
    """Run all tests"""
    print("BLIP-2 Handler Local Test Suite")
    print("=" * 60)

    try:
        # Test 1: Base64 input
        result1 = test_base64_input()
        validate_results(result1)

        # Test 2: URL input (optional - requires internet)
        try:
            result2 = test_url_input()
            validate_results(result2)
        except Exception as e:
            print(f"URL test skipped: {e}")

        # Test 3: Minimal input
        result3 = test_minimal_input()
        validate_results(result3)

        # Test 4: Error handling
        test_error_handling()

        print("\n" + "=" * 60)
        print("✅ All tests completed!")
        print("=" * 60)

    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()