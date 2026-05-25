IMAGE ?= viper/openplc-basic-water-tank
TAG ?= latest

.PHONY: build clean

build:
	docker build -t $(IMAGE):$(TAG) .

clean:
	docker rmi $(IMAGE):$(TAG)