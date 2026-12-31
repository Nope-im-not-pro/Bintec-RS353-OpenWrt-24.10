FROM debian:bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends \
	bison build-essential ca-certificates file flex gawk gettext git \
	libncurses-dev libssl-dev perl python3 python3-dev python3-setuptools \
	rsync swig unzip wget xz-utils zlib1g-dev zstd \
	&& rm -rf /var/lib/apt/lists/*
ENV HOME=/tmp
WORKDIR /build
