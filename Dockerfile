FROM pytorch/pytorch:2.0.1-cuda11.8-cudnn8-runtime

WORKDIR /

# Install system dependencies
RUN apt-get update && apt-get install -y \
    git \
    wget \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt /requirements.txt
RUN pip install --no-cache-dir -r /requirements.txt

# Copy handler
COPY handler.py /handler.py

# Download model weights during build (optional - speeds up cold starts)
RUN python -c "from transformers import Blip2Processor, Blip2ForConditionalGeneration; \
    Blip2Processor.from_pretrained('Salesforce/blip2-opt-2.7b'); \
    Blip2ForConditionalGeneration.from_pretrained('Salesforce/blip2-opt-2.7b')"

# RunPod handler
CMD ["python", "-u", "/handler.py"]