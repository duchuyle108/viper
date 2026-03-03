IMAGE ?= viper/defender-v1
TAG ?= latest

.PHONY: build push run shell clean

build:
	docker build -t $(IMAGE):$(TAG) .


clean:
	docker rmi $(IMAGE):$(TAG) || true