IMAGE_NAME ?= viper/hmi_v1
IMAGE_TAG ?= latest

.PHONY: build clean rebuild

build:
	docker build \
		-f Dockerfile \
		-t $(IMAGE_NAME):$(IMAGE_TAG) \
		../..

clean:
	-docker rmi \
		$(IMAGE_NAME):$(IMAGE_TAG)

rebuild: clean build
