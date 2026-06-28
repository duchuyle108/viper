IMAGE ?= viper/ews_v1
TAG ?= latest

.PHONY: build clean rebuild

build:
	docker build -f Dockerfile -t $(IMAGE):$(TAG) ../..

clean:
	-docker image rm $(IMAGE):$(TAG)

rebuild: clean build
