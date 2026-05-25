#!/bin/sh

set -eu

useradd -m -s /bin/bash engineer || true

echo "engineer:engineer" | chpasswd
echo "root:root" | chpasswd

usermod -aG sudo engineer