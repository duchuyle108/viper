IMAGE ?= viper/ews_v1
TAG ?= latest


build:
	docker build -t $(IMAGE):$(TAG) .

clean:
	docker image rm $(IMAGE):$(TAG)

rebuild: clean build