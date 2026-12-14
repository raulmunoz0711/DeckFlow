FROM cloudflare/cloudflared:latest AS upstream
FROM alpine:3.22
RUN apk add --no-cache ca-certificates
COPY --from=upstream /usr/local/bin/cloudflared /usr/local/bin/cloudflared
COPY run-tunnel.sh /usr/local/bin/run-tunnel.sh
RUN chmod 755 /usr/local/bin/run-tunnel.sh
USER 65532:65532
ENTRYPOINT ["/bin/sh", "/usr/local/bin/run-tunnel.sh"]
