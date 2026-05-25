IMAGE_NAME ?= viper/attacker_v1
IMAGE_TAG ?= latest
API_PORT ?= 9000

.PHONY: build clean rebuild

build:
	docker build -t $(IMAGE_NAME):$(IMAGE_TAG) .

clean:
	docker rmi $(IMAGE_NAME):$(IMAGE_TAG) || true

rebuild: clean build