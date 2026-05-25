#!/bin/sh

set -eu

mkdir -p /var/run/sshd

service openbsd-inetd start