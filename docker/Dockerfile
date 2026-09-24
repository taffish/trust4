ARG BASE_IMAGE=debian:12-slim@sha256:3783cc01769c7b2b1b83a5c5ad96c815348e28ed7da68e2e3687004faa906251
FROM ${BASE_IMAGE} AS builder
ARG TRUST4_COMMIT=4032f90b82b3cca6d56aaa7645cc7ee51dd3889c
ARG TRUST4_SHA256=b63ed6658d50262fcd2c7c093d75a88a625e066e9d3f44acee744db4b452f274
RUN apt-get -o Acquire::Retries=5 update \
 && apt-get -o Acquire::Retries=5 install -y --no-install-recommends build-essential ca-certificates curl zlib1g-dev \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /build/trust4
RUN curl -fL --retry 5 --retry-all-errors --connect-timeout 30 \
      "https://codeload.github.com/liulab-dfci/TRUST4/tar.gz/${TRUST4_COMMIT}" -o /tmp/trust4.tar.gz \
 && echo "${TRUST4_SHA256}  /tmp/trust4.tar.gz" | sha256sum -c - \
 && tar -xzf /tmp/trust4.tar.gz --strip-components=1 \
 && make -C samtools-0.1.19 -j2 lib CFLAGS='-O2 -fcommon' \
 && make -j2 CXXFLAGS='-O3 -Wall' \
 && strip trust4 bam-extractor fastq-extractor annotator \
 && mkdir -p /opt/trust4/licenses /opt/trust4/provenance \
 && cp trust4 bam-extractor fastq-extractor annotator run-trust4 *.pl *.fa *.list README.md trust-example-test.sh /opt/trust4/ \
 && cp -r scripts mouse example /opt/trust4/ \
 && cp LICENSE.txt /opt/trust4/licenses/TRUST4-MIT.txt \
 && cp samtools-0.1.19/COPYING /opt/trust4/licenses/SAMtools-MIT.txt \
 && { printf '#!/usr/bin/env python3\n'; sed '3d' scripts/trust-cluster.py; } > /opt/trust4/scripts/trust-cluster.py \
 && chmod 0755 /opt/trust4/run-trust4 /opt/trust4/*.pl /opt/trust4/trust-example-test.sh /opt/trust4/scripts/*.pl /opt/trust4/scripts/*.py \
 && printf 'upstream_version=1.1.10\nupstream_commit=%s\nsource_sha256=%s\nruntime_version=v1.1.10-r639\n' \
      "$TRUST4_COMMIT" "$TRUST4_SHA256" > /opt/trust4/provenance/source.txt \
 && cd /opt/trust4 && sha256sum *.fa *.list mouse/*.fa > provenance/references.sha256

FROM ${BASE_IMAGE}
RUN apt-get -o Acquire::Retries=5 update \
 && apt-get -o Acquire::Retries=5 install -y --no-install-recommends ca-certificates curl wget perl python3 libstdc++6 zlib1g \
 && mkdir -p /usr/share/trust4-taffish \
 && dpkg-query -W -f='${Package}\t${Version}\t${Installed-Size}\n' > /usr/share/trust4-taffish/debian-packages.tsv \
 && rm -rf /var/lib/apt/lists/* /var/cache/apt/archives/* \
 && find /usr/lib/python3.11 /usr/share/python3 -type d -name __pycache__ -prune -exec rm -rf {} +
COPY --from=builder /opt/trust4 /opt/trust4
COPY docker/trust4-reference.py /usr/local/bin/trust4-reference
COPY docker/smoke.py /usr/share/trust4-taffish/smoke.py
COPY docker/THIRD-PARTY-NOTICES.txt /opt/trust4/licenses/THIRD-PARTY-NOTICES.txt
ENV PATH=/opt/trust4:/opt/trust4/scripts:$PATH \
    PYTHONDONTWRITEBYTECODE=1 TAFFISH_ENV=TAFFISH TAFFISH_NAME=trust4
RUN chmod 0755 /usr/local/bin/trust4-reference \
 && python3 /usr/share/trust4-taffish/smoke.py identity \
 && cd /opt/trust4 && sha256sum -c provenance/references.sha256 \
 && for binary in trust4 bam-extractor fastq-extractor annotator; do \
      ldd "/opt/trust4/$binary" > /tmp/ldd.txt; ! grep -F 'not found' /tmp/ldd.txt; done \
 && rm /tmp/ldd.txt
WORKDIR /work
