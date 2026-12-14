#!/usr/bin/env bash
# Run on the Mac that hosts DeckFlow. Trust enrollment on iPhone is manual.
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"

for tool in docker mkcert openssl; do
  if ! command -v "$tool" >/dev/null; then
    if [[ $tool == mkcert ]]; then
      printf '%s\n' 'Install mkcert first: brew install mkcert' >&2
    else
      printf 'Required command unavailable: %s\n' "$tool" >&2
    fi
    exit 1
  fi
done
docker compose version >/dev/null

lan_ip="${1:-$(ipconfig getifaddr en0 2>/dev/null || true)}"
if ! [[ "$lan_ip" =~ ^(10\.[0-9]{1,3}|172\.(1[6-9]|2[0-9]|3[01])|192\.168)\.[0-9]{1,3}\.[0-9]{1,3}$ ]]; then
  printf '%s\n' 'Pass the Mac’s private Wi-Fi IPv4 address: bash setup-phone-https.sh 192.168.x.x' >&2
  exit 1
fi
IFS=. read -r a b c d <<<"$lan_ip"
for part in "$a" "$b" "$c" "$d"; do
  if (( 10#$part > 255 )); then
    printf '%s\n' 'Invalid IPv4 address.' >&2
    exit 1
  fi
done

umask 077
tls_dir="$PWD/.deckflow-tls"
mkdir -p "$tls_dir/ca" "$tls_dir/server"
# Use a DeckFlow-specific development CA. Do not install it into the Mac's
# trust store, and never mount or transfer its private key.
export CAROOT="$tls_dir/ca"
mkcert -cert-file "$tls_dir/server/cert.pem" -key-file "$tls_dir/server/key.pem" "$lan_ip"
openssl x509 -in "$CAROOT/rootCA.pem" -outform DER -out "$tls_dir/DeckFlow-Local-CA.cer"
openssl verify -CAfile "$CAROOT/rootCA.pem" "$tls_dir/server/cert.pem"

export DECKFLOW_LAN_IP="$lan_ip"
export DECKFLOW_PUBLIC_URL="https://$lan_ip:5443"
docker compose -f compose.yaml -f compose.lan-https.yaml up -d --build tls-gateway
docker compose -f compose.yaml -f compose.lan-https.yaml exec -T tls-gateway nginx -t

printf '\nPhone HTTPS address: %s\n' "$DECKFLOW_PUBLIC_URL"
printf 'AirDrop ONLY this public certificate to your own iPhone: %s\n' "$tls_dir/DeckFlow-Local-CA.cer"
printf '%s\n' 'Install the profile in Settings, then enable it in General > About > Certificate Trust Settings.' \
  'Open DeckFlow on your Mac and hard-refresh to generate a new Phone QR. Never share rootCA-key.pem.'
