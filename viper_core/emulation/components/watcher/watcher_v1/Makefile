IMAGE_NAME=viper/watcher_v1
IMAGE_TAG=latest

FULL_IMAGE=$(IMAGE_NAME):$(IMAGE_TAG)

.PHONY: build clean rebuild

build:
	docker build -t $(FULL_IMAGE) .

clean:
	-docker rmi $(FULL_IMAGE)

rebuild: clean build