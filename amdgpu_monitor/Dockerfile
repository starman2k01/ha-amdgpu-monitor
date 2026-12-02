FROM alpine:3.24

# amdgpu_top: official static (musl) release binary, pinned and checksum-verified.
ARG AMDGPU_TOP_VERSION=0.11.5
ARG AMDGPU_TOP_SHA256=3500b0ea38c13d6640a5777d8c35442ee4010d8acfad5ac716910c65dc555e1e

RUN apk add --no-cache python3 py3-paho-mqtt libdrm \
 && wget -q -O /tmp/amdgpu_top.tar.gz \
      "https://github.com/Umio-Yasuno/amdgpu_top/releases/download/v${AMDGPU_TOP_VERSION}/amdgpu_top-${AMDGPU_TOP_VERSION}-x86_64-unknown-linux-musl.tar.gz" \
 && echo "${AMDGPU_TOP_SHA256}  /tmp/amdgpu_top.tar.gz" | sha256sum -c - \
 && tar -xzf /tmp/amdgpu_top.tar.gz -C /usr/local/bin amdgpu_top \
 && rm /tmp/amdgpu_top.tar.gz \
 && amdgpu_top --version

COPY run.py /run.py

CMD ["python3", "-u", "/run.py"]
