#!/usr/bin/env bash
set -e
sudo apt update
sudo apt install -y git zip unzip openjdk-17-jdk python3-pip python3-venv \
  build-essential autoconf libtool pkg-config zlib1g-dev libncurses-dev \
  libtinfo6 cmake libffi-dev libssl-dev
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip setuptools wheel
python -m pip install buildozer cython==0.29.36
buildozer android debug
