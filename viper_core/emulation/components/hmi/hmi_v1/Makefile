IMAGE_NAME=viper/hmi_v1
IMAGE_TAG=latest

build:
	docker build \
		-t $(IMAGE_NAME):$(IMAGE_TAG) \
		.

clean:
	docker rmi \
		$(IMAGE_NAME):$(IMAGE_TAG)

rebuild: clean build