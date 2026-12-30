#!/usr/bin/env bash
# Se ejecuta una sola vez, como root, en el primer arranque.
set -Eeuo pipefail

# Evita que apt se detenga a hacer preguntas.
export DEBIAN_FRONTEND=noninteractive

apt-get update -y
apt-get upgrade -y
apt-get install -y ca-certificates curl git gnupg jq

# Repositorio oficial de Docker.
install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
chmod a+r /etc/apt/keyrings/docker.asc
. /etc/os-release
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu ${UBUNTU_CODENAME:-$VERSION_CODENAME} stable" \
  > /etc/apt/sources.list.d/docker.list

apt-get update -y
apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
systemctl enable --now docker

# Permite al usuario ubuntu usar Docker sin sudo.
usermod -aG docker ubuntu

# 2 GB de swap para absorber picos de memoria.
fallocate -l 2G /swapfile
chmod 600 /swapfile
mkswap /swapfile
swapon /swapfile
echo '/swapfile none swap sw 0 0' >> /etc/fstab

# Carpeta VACÍA para poder clonar dentro. No guardes secretos en este script.
install -d -m 0750 -o ubuntu -g ubuntu /opt/workflow-saas