FROM rust:1-bookworm AS subtile_ocr_builder

RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr \
    libtesseract-dev \
    libleptonica-dev \
    clang \
    pkg-config \
    && rm -rf /var/lib/apt/lists/*

RUN cargo install subtile-ocr

FROM python:3.12-slim-bookworm

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    lsdvd \
    mkvtoolnix \
    tesseract-ocr \
    tesseract-ocr-eng \
    libglib2.0-0 \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY --from=subtile_ocr_builder /usr/local/cargo/bin/subtile-ocr /usr/local/bin/subtile-ocr

COPY requirements.docker.txt /tmp/requirements.docker.txt
RUN pip install --no-cache-dir --upgrade pip setuptools wheel && \
    pip install --no-cache-dir -r /tmp/requirements.docker.txt && \
    pip install --no-cache-dir pgsocr

COPY ./ /app/

RUN pip install --no-cache-dir --no-build-isolation -e ".[tags,profanity,keywords_llm]"

ENTRYPOINT ["vob_subtitle_extractor"]
