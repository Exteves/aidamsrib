# Tools for the AIdam's Rib harness: PDF/OCR in Portuguese, Python for reports and Node for the site.
# The repository (with the private trees/) is mounted at run time and never copied into the image;
# the build context is this folder only.
FROM node:24-bookworm-slim

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONDONTWRITEBYTECODE=1 \
    AIDAMS_CONTAINER=1 \
    HF_HOME=/home/node/.cache/huggingface

RUN apt-get update \
  && apt-get install -y --no-install-recommends \
    python3 python3-venv ca-certificates git \
    poppler-utils tesseract-ocr tesseract-ocr-por tesseract-ocr-osd ocrmypdf \
  && rm -rf /var/lib/apt/lists/*

# The node user takes the host user's IDs, so files written to the mounted trees keep their owner.
ARG AIDAMS_UID=1000
ARG AIDAMS_GID=1000
RUN if [ "$AIDAMS_GID" != "$(id -g node)" ]; then groupmod -o -g "$AIDAMS_GID" node; fi \
  && if [ "$AIDAMS_UID" != "$(id -u node)" ]; then usermod -o -u "$AIDAMS_UID" -g "$AIDAMS_GID" node; fi \
  && chown -R node:node /home/node

# Mount points for the named volumes: an empty volume inherits this ownership,
# so dependencies installed by the node user stay out of the host checkout.
RUN mkdir -p /workspace/site/node_modules /workspace/site/.astro /workspace/.venv /home/node/.cache \
  && chown -R node:node /workspace /home/node/.cache

COPY entrypoint.sh /usr/local/bin/aidams-entrypoint
RUN chmod 0755 /usr/local/bin/aidams-entrypoint

USER node
WORKDIR /workspace
ENTRYPOINT ["aidams-entrypoint"]
CMD ["npm", "--prefix", "site", "run", "dev:container"]
