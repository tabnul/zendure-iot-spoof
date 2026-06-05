FROM python:3.12-slim

ARG ZENDURE_CERT_BASE_URL=https://raw.githubusercontent.com/emqx/emqx/v4.4.0/etc/certs

RUN apt-get update && apt-get install -qy --no-install-recommends \
    curl \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p /certs \
    && curl -fsSL "${ZENDURE_CERT_BASE_URL}/cacert.pem" -o /certs/cacert.pem \
    && curl -fsSL "${ZENDURE_CERT_BASE_URL}/cert.pem"   -o /certs/cert.pem \
    && curl -fsSL "${ZENDURE_CERT_BASE_URL}/key.pem"    -o /certs/key.pem \
    && chmod 0644 /certs/*.pem

COPY sniff_server.py /sniff_server.py

EXPOSE 8883
CMD ["python3", "/sniff_server.py"]
