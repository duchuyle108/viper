IMAGE_NAME ?= viper/attacker_v1
IMAGE_TAG ?= latest
MGMT_API_PORT ?= 9999
DOCKERFILE ?= ./Dockerfile
BUILD_CONTEXT ?= ../..

.PHONY: build clean rebuild

build:
	docker build -f $(DOCKERFILE) -t $(IMAGE_NAME):$(IMAGE_TAG) $(BUILD_CONTEXT)

clean:
	docker rmi $(IMAGE_NAME):$(IMAGE_TAG) || true

rebuild: clean build
