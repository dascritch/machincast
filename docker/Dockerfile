# Poste de développement MachinCast dans un conteneur Ubuntu 26.04 LTS.
# Usage : voir docker-compose.yml à la racine.
FROM ubuntu:26.04

ENV DEBIAN_FRONTEND=noninteractive \
	LANG=C.UTF-8 \
	TZ=Europe/Paris

RUN apt-get update -y \
	&& apt-get install -y --no-install-recommends \
		ca-certificates \
		git \
		sudo \
		tzdata \
		python3-venv \
		python3-dev \
		build-essential \
		pkg-config \
		libgirepository-2.0-dev \
		libcairo2-dev \
		gir1.2-gstreamer-1.0 \
		gstreamer1.0-plugins-base \
		gstreamer1.0-plugins-good \
		gstreamer1.0-plugins-bad \
		gstreamer1.0-alsa \
		gstreamer1.0-pulseaudio \
		gstreamer1.0-pipewire \
		pipewire \
		pipewire-bin \
		wireplumber \
		libmagic1t64 \
		postgresql \
		bash-completion \
		acl \
		bats \
		shellcheck \
		desktop-file-utils \
		php-cli \
		openssl \
		libegl1 \
		libgl1 \
		libxkbcommon0 \
		libxkbcommon-x11-0 \
		libxkbfile1 \
		libfontconfig1 \
		libdbus-1-3 \
		fonts-dejavu-core \
	&& rm -rf /var/lib/apt/lists/*

COPY entrypoint.sh /usr/local/bin/machincast-entrypoint
RUN chmod 0755 /usr/local/bin/machincast-entrypoint

WORKDIR /work
ENTRYPOINT ["/usr/local/bin/machincast-entrypoint"]
CMD ["sleep", "infinity"]
