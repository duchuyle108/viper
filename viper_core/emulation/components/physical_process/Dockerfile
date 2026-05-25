FROM python:3.13-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1

# Install deps first for better caching
RUN apt-get update && apt-get install -y \
    iproute2 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN python -m pip install --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy runtime + source code into the image
COPY runtime.py .
COPY src ./src

# Container starts the runtime; env vars control which process runs
CMD ["python", "runtime.py"]