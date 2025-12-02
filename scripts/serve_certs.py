#!/usr/bin/env python3
"""
Simple HTTP server to serve certificates for download from Kali VM
Run this on Windows, then access from Kali VM browser
"""

import http.server
import socketserver
import os
import sys

PORT = 8000
CERTS_DIR = os.path.join(os.path.dirname(__file__), "certs")

class CertHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=CERTS_DIR, **kwargs)

    def end_headers(self):
        # Add CORS headers for browser access
        self.send_header('Access-Control-Allow-Origin', '*')
        super().end_headers()

if __name__ == "__main__":
    os.chdir(os.path.dirname(__file__))

    print("=" * 60)
    print("Certificate Download Server")
    print("=" * 60)
    print(f"Serving certificates from: {CERTS_DIR}")
    print(f"Server running on port: {PORT}")
    print()
    print("Download URLs from Kali VM:")
    print(f"  CA Cert:     http://192.168.1.8:{PORT}/ca.crt")
    print(f"  Client Cert: http://192.168.1.8:{PORT}/clients/example_device/client.crt")
    print(f"  Client Key:  http://192.168.1.8:{PORT}/clients/example_device/client.key")
    print()
    print("Download commands from Kali VM:")
    print(f"  mkdir -p /home/kali/Desktop/kaliVMclientcert")
    print(f"  cd /home/kali/Desktop/kaliVMclientcert")
    print(f"  curl -O http://192.168.1.8:{PORT}/ca.crt")
    print(f"  curl -o client.crt http://192.168.1.8:{PORT}/clients/example_device/client.crt")
    print(f"  curl -o client.key http://192.168.1.8:{PORT}/clients/example_device/client.key")
    print(f"  chmod 600 client.key")
    print()
    print("Press Ctrl+C to stop the server")
    print("=" * 60)
    print()

    with socketserver.TCPServer(("", PORT), CertHandler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nServer stopped.")
            sys.exit(0)
