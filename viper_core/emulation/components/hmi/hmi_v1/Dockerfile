FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y \
    iproute2 \
    && rm -rf /var/lib/apt/lists/*

COPY hmi/hmi_v1/requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY common ./common
COPY hmi/hmi_v1/app ./app

EXPOSE 80
EXPOSE 9999

CMD ["python", "-m", "app.main"]
