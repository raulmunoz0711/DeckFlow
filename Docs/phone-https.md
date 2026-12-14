# Live phone camera on the same Wi-Fi

A link such as `http://192.168.4.26:5173` can upload files but cannot
open Safari's live camera. Use a trusted HTTPS address for that. This
option runs entirely on your local network; you do not need Cloudflare.

1. On your Mac, start Docker Desktop and run `brew install mkcert` if
   mkcert isn't installed. From the DeckFlow folder run
   `bash setup-phone-https.sh`. If it doesn't detect the correct Wi-Fi IP,
   find the IPv4 address under System Settings → Wi-Fi → Details → TCP/IP
   and pass that address as the argument.
2. AirDrop **only** `.deckflow-tls/DeckFlow-Local-CA.cer` from your Mac
   to your iPhone. The Finder shortcut Command+Shift+G can open the folder
   printed by the script. Never transfer `rootCA-key.pem` or `key.pem`.
3. On the iPhone, open Settings → Profile Downloaded (or General →
   VPN & Device Management) and install the certificate profile you just
   transferred. Then open Settings → General → About → Certificate Trust
   Settings and enable full trust for that local certificate. See
   [Apple's instructions](https://support.apple.com/en-us/102390).
4. With both devices on the same Wi-Fi, refresh DeckFlow on the Mac at
   `http://localhost:5173` and scan the **new** Phone QR. Confirm Safari's
   address is `https://<your Mac IP>:5443` and opens without a certificate
   warning. In DeckFlow tap **Auto scan → Open web camera** and allow
   access. Hold the front inside the outline until it captures, then flip
   to the back. Use the optional left/right guides only if you want edge
   evidence. Tap **Grade card** after both faces are saved.

If the live preview isn't available, use **Take photo** to ask your phone
for a still photo, or upload a JPEG. These two controls don't auto-capture.

If the Wi-Fi IP changes, rerun the script and refresh the QR. Keeping
`.deckflow-tls/ca` preserves the existing CA, so the phone doesn't need
to enroll again. If the phone cannot even load the HTTPS page, confirm
both devices share a Wi-Fi network that permits devices to talk to each
other. Guest and managed networks may isolate devices. This setup is for
development on devices you control, not production or public access.
Remove the local certificate profile from the iPhone when finished.
