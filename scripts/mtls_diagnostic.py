#!/usr/bin/env python3
"""
Diagnostic script to test mTLS connection from Kali VM
"""

import requests
import ssl
import socket
import urllib3
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Disable SSL warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

def test_basic_connectivity():
    """Test basic network connectivity"""
    print("🔍 Testing basic connectivity...")
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(10)
        result = sock.connect_ex(('192.168.1.8', 443))
        sock.close()
        if result == 0:
            print("✅ Port 443 is accessible")
            return True
        else:
            print(f"❌ Port 443 is not accessible: {result}")
            return False
    except Exception as e:
        print(f"❌ Connection test failed: {e}")
        return False

def test_ssl_handshake():
    """Test SSL handshake without client certificate"""
    print("\n🔍 Testing SSL handshake...")
    try:
        context = ssl.create_default_context()
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
        
        with socket.create_connection(('192.168.1.8', 443), timeout=10) as sock:
            with context.wrap_socket(sock, server_hostname='192.168.1.8') as ssock:
                print("✅ SSL handshake successful")
                print(f"   Server certificate: {ssock.getpeercert()}")
                return True
    except Exception as e:
        print(f"❌ SSL handshake failed: {e}")
        return False

def test_mtls_connection():
    """Test mTLS connection with client certificate"""
    print("\n🔍 Testing mTLS connection...")
    
    # Certificate paths
    ca_cert = "/home/kali/Desktop/kaliVMclientcert/ca.crt"
    client_cert = "/home/kali/Desktop/kaliVMclientcert/client.crt"
    client_key = "/home/kali/Desktop/kaliVMclientcert/client.key"
    
    try:
        # Create session with mTLS
        session = requests.Session()
        session.cert = (client_cert, client_key)
        session.verify = ca_cert
        
        # Test health endpoint
        response = session.get('https://192.168.1.8/health', timeout=10)
        print(f"✅ mTLS connection successful: {response.status_code}")
        print(f"   Response: {response.text}")
        return True
        
    except requests.exceptions.SSLError as e:
        print(f"❌ SSL Error: {e}")
        return False
    except requests.exceptions.ConnectionError as e:
        print(f"❌ Connection Error: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

def test_certificate_files():
    """Test if certificate files exist and are readable"""
    print("\n🔍 Testing certificate files...")
    
    files = [
        "/home/kali/Desktop/kaliVMclientcert/ca.crt",
        "/home/kali/Desktop/kaliVMclientcert/client.crt",
        "/home/kali/Desktop/kaliVMclientcert/client.key"
    ]
    
    for file_path in files:
        try:
            with open(file_path, 'r') as f:
                content = f.read()
                if "BEGIN CERTIFICATE" in content or "BEGIN PRIVATE KEY" in content:
                    print(f"✅ {file_path}: Valid format")
                else:
                    print(f"❌ {file_path}: Invalid format")
        except FileNotFoundError:
            print(f"❌ {file_path}: File not found")
        except Exception as e:
            print(f"❌ {file_path}: Error reading file: {e}")

def main():
    print("🔐 mTLS Connection Diagnostic Tool")
    print("=" * 50)
    
    # Test certificate files
    test_certificate_files()
    
    # Test basic connectivity
    if not test_basic_connectivity():
        print("\n❌ Basic connectivity failed. Check network and firewall.")
        return
    
    # Test SSL handshake
    if not test_ssl_handshake():
        print("\n❌ SSL handshake failed. Check server certificate.")
        return
    
    # Test mTLS connection
    if test_mtls_connection():
        print("\n🎉 mTLS connection is working!")
    else:
        print("\n❌ mTLS connection failed. Check client certificates.")

if __name__ == "__main__":
    main()
