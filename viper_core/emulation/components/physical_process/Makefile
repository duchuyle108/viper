IMAGE ?= viper/physical_process_v1
TAG ?= latest

.PHONY: build

build:
	docker build -t $(IMAGE):$(TAG) .

clean:
	docker rmi $(IMAGE):$(TAG)

rebuild: clean build
