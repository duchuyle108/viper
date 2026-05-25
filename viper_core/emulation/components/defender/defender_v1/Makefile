IMAGE ?= viper/defender-v1
TAG ?= latest

.PHONY: build push run shell clean

build:
	docker build -t $(IMAGE):$(TAG) .

# Local test run (host networking is simplest for debugging)
run:
	docker run --rm -it \
	  --network host \
	  --cap-add=NET_RAW --cap-add=NET_ADMIN \
	  -e DEFENDER_IFACE=eth1 \
	  -e ENTERPRISE_SUBNET=10.10.10.0/24 \
	  -e SUPERVISORY_SUBNET=10.10.20.0/24 \
	  -e CONTROL_SUBNET=10.10.30.0/24 \
	  -e BPF_FILTER=ip \
	  -e API_PORT=8080 \
	  -e SUPERVISORY_HOST_IPS_JSON='{"hmi":"10.10.20.10","ews":"10.10.20.11"}' \
	  $(IMAGE):$(TAG)

clean:
	docker rmi $(IMAGE):$(TAG) || true