IMAGE_NAME=viper/client_v1
IMAGE_TAG=latest

build:
	docker build \
		-t $(IMAGE_NAME):$(IMAGE_TAG) \
		.

clean:
	docker image rm $(IMAGE_NAME):$(IMAGE_TAG)

rebuild: clean build