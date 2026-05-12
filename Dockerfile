FROM n8nio/n8n:2.19.5

USER root

# Reinstall apk-tools using the static binary workaround
RUN ARCH=$(uname -m) && \
    wget -qO- "http://dl-cdn.alpinelinux.org/alpine/latest-stable/main/${ARCH}/" | \
    grep -o 'href="apk-tools-static-[^"]*\.apk"' | head -1 | cut -d'"' -f2 | \
    xargs -I {} wget -q "http://dl-cdn.alpinelinux.org/alpine/latest-stable/main/${ARCH}/{}" && \
    tar -xzf apk-tools-static-*.apk && \
    ./sbin/apk.static -X http://dl-cdn.alpinelinux.org/alpine/latest-stable/main \
    -U --allow-untrusted add apk-tools && \
    rm -rf sbin apk-tools-static-*.apk

# Install ffmpeg and pipx
RUN apk add --no-cache ffmpeg pipx

USER node

# Install yt-dlp using pipx as the node user
RUN pipx install yt-dlp
RUN pipx install auto-editor

# Add the local bin directory to PATH so n8n's Execute Command node can find yt-dlp
ENV PATH="/home/node/.local/bin:${PATH}"
