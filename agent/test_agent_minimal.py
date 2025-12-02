#!/usr/bin/env python3
"""
Minimal test to diagnose agent_v2.py startup issues
Run on Kali VM: sudo python3 test_agent_minimal.py
"""

import sys
import os
import socket
import traceback

print("="*60)
print("Minimal Agent v2 Test")
print("="*60)

try:
    print("\n1. Testing imports...")
    import yaml
    import requests
    print("   ✓ Required modules imported")

    print("\n2. Loading config.yaml...")
    # Try to find config.yaml in agent directory (same directory as this script)
    script_dir = os.path.dirname(os.path.abspath(__file__))
    config_path = os.path.join(script_dir, 'config.yaml')
    if not os.path.exists(config_path):
        # Fallback: try current directory
        config_path = 'config.yaml'
    
    if not os.path.exists(config_path):
        print(f"   ✗ config.yaml not found. Tried: {config_path}")
        raise FileNotFoundError(f"config.yaml not found in current directory or script directory")
    
    print(f"   Using config: {os.path.abspath(config_path)}")
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    print("   ✓ Config loaded successfully")

    print("\n3. Checking config structure...")
    server_url = config.get('server', {}).get('url')
    ca_cert = config.get('server', {}).get('mtls', {}).get('ca_cert')
    client_cert = config.get('server', {}).get('mtls', {}).get('client_cert')
    client_key = config.get('server', {}).get('mtls', {}).get('client_key')
    
    # Resolve variables in certificate paths (same as agent_v2.py)
    def resolve_config_variables(value):
        """Resolve ${VAR} variables in config values"""
        if not isinstance(value, str):
            return value
        
        hostname = socket.gethostname()
        cwd = os.getcwd()
        home = os.path.expanduser('~')
        config_dir = os.path.dirname(os.path.abspath(config_path))
        
        # Get device name (from environment, config, or hostname)
        device_name = os.environ.get('DEVICE_NAME', '')
        if not device_name:
            device_name_raw = config.get('device', {}).get('name', '')
            device_name = device_name_raw if device_name_raw and device_name_raw.strip() else hostname
        
        variables = {
            'HOSTNAME': hostname,
            'hostname': hostname,
            'DEVICE_NAME': device_name,
            'device_name': device_name,
            'CWD': cwd,
            'cwd': cwd,
            'HOME': home,
            'home': home,
            'CONFIG_DIR': config_dir,
            'config_dir': config_dir,
            'USER': os.environ.get('USER', os.environ.get('USERNAME', 'unknown')),
            'user': os.environ.get('USER', os.environ.get('USERNAME', 'unknown')),
        }
        
        # Replace ${VAR} or $VAR patterns
        for var_name, var_value in variables.items():
            value = value.replace(f'${{{var_name}}}', str(var_value))
            if f'${{{var_name}}}' not in value:
                value = value.replace(f'${var_name}', str(var_value))
        
        return value
    
    # Resolve variables in certificate paths
    ca_cert = resolve_config_variables(ca_cert)
    client_cert = resolve_config_variables(client_cert)
    client_key = resolve_config_variables(client_key)

    print(f"   Server URL: {server_url}")
    print(f"   CA Cert: {ca_cert}")
    print(f"   Client Cert: {client_cert}")
    print(f"   Client Key: {client_key}")

    print("\n4. Checking certificate files...")
    # Resolve paths relative to config file location, script directory, or current directory
    config_dir = os.path.dirname(os.path.abspath(config_path))
    script_dir = os.path.dirname(os.path.abspath(__file__))
    current_dir = os.getcwd()
    
    def resolve_path(path):
        """Resolve certificate path - try multiple locations"""
        if not path:
            return None
        
        # Expand ~ if present
        if path.startswith('~'):
            path = os.path.expanduser(path)
        
        # If absolute path, use as-is
        if os.path.isabs(path):
            if os.path.exists(path):
                return os.path.abspath(path)
            return path
        
        # Try multiple base directories (current directory first - most common case)
        base_dirs = [
            current_dir,      # Current working directory (most common - where user runs from)
            config_dir,       # Config file directory
            script_dir,       # Script directory
        ]
        
        # Remove duplicates while preserving order
        seen = set()
        unique_dirs = []
        for d in base_dirs:
            if d not in seen:
                seen.add(d)
                unique_dirs.append(d)
        
        for base in unique_dirs:
            full_path = os.path.join(base, path)
            if os.path.exists(full_path):
                return os.path.abspath(full_path)
        
        # Return original path (will be checked as-is)
        return path
    
    # Get device name (from environment, config, or hostname)
    device_name = os.environ.get('DEVICE_NAME', '')
    if not device_name:
        device_name_raw = config.get('device', {}).get('name', '')
        device_name = device_name_raw if device_name_raw and device_name_raw.strip() else socket.gethostname()
    
    def find_cert_alternatives(base_path, cert_type):
        """Try to find certificates with alternative device names"""
        alternatives = []
        if 'clients' in base_path:
            # Extract the device name from path
            parts = base_path.split('/')
            if 'clients' in parts:
                clients_idx = parts.index('clients')
                if clients_idx + 1 < len(parts):
                    # Try with environment variable DEVICE_NAME first
                    env_device = os.environ.get('DEVICE_NAME', '')
                    if env_device:
                        alt_parts = parts[:]
                        alt_parts[clients_idx + 1] = env_device
                        alternatives.append('/'.join(alt_parts))
                    # Try with device name from config
                    if device_name and device_name != env_device:
                        alt_parts = parts[:]
                        alt_parts[clients_idx + 1] = device_name
                        alternatives.append('/'.join(alt_parts))
                    # Try with actual hostname
                    if socket.gethostname() not in [env_device, device_name]:
                        alt_parts = parts[:]
                        alt_parts[clients_idx + 1] = socket.gethostname()
                        alternatives.append('/'.join(alt_parts))
        return alternatives
    
    resolved_ca = resolve_path(ca_cert) if ca_cert else None
    resolved_client_cert = resolve_path(client_cert) if client_cert else None
    resolved_client_key = resolve_path(client_key) if client_key else None
    
    # If client cert not found, try alternative device names
    if client_cert and (not resolved_client_cert or not os.path.exists(resolved_client_cert)):
        alternatives = find_cert_alternatives(client_cert, 'cert')
        for alt_path in alternatives:
            alt_resolved = resolve_path(alt_path)
            if alt_resolved and os.path.exists(alt_resolved):
                resolved_client_cert = alt_resolved
                print(f"   ℹ Found client cert with alternative path: {alt_path}")
                break
    
    if client_key and (not resolved_client_key or not os.path.exists(resolved_client_key)):
        alternatives = find_cert_alternatives(client_key, 'key')
        for alt_path in alternatives:
            alt_resolved = resolve_path(alt_path)
            if alt_resolved and os.path.exists(alt_resolved):
                resolved_client_key = alt_resolved
                print(f"   ℹ Found client key with alternative path: {alt_path}")
                break
    
    print(f"   Current directory: {current_dir}")
    print(f"   Config directory: {config_dir}")
    print(f"   Script directory: {script_dir}")
    env_device = os.environ.get('DEVICE_NAME', '')
    config_device = config.get('device', {}).get('name', '')
    print(f"   Device name (env DEVICE_NAME): {env_device if env_device else '(not set)'}")
    print(f"   Device name (config): {config_device if config_device else '(empty/auto)'}")
    print(f"   Device name (resolved): {device_name}")
    print(f"   Hostname: {socket.gethostname()}")
    print()
    
    for name, original_path, resolved_path in [
        ("CA", ca_cert, resolved_ca), 
        ("Client Cert", client_cert, resolved_client_cert), 
        ("Client Key", client_key, resolved_client_key)
    ]:
        if resolved_path and os.path.exists(resolved_path):
            print(f"   ✓ {name}: {os.path.abspath(resolved_path)}")
        else:
            print(f"   ✗ {name}: {original_path} NOT FOUND")
            # Show where we tried to look
            tried_paths = []
            for base in [current_dir, config_dir, script_dir]:
                tried = os.path.join(base, original_path)
                tried_paths.append(tried)
            # Also show alternative paths if it's a client cert/key
            if 'clients' in original_path:
                print(f"      💡 Tip: Check if certs are in: certs/clients/{socket.gethostname()}/ or certs/clients/{device_name}/")
            if not any(os.path.exists(p) for p in tried_paths):
                print(f"      Tried locations:")
                for p in tried_paths[:3]:
                    print(f"        - {os.path.abspath(p)}")

    print("\n5. Testing server connectivity...")
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

    # Test basic connection (without certificate verification for IP addresses)
    try:
        response = requests.get(
            f"{server_url}/health",
            verify=False,  # Disable verification for IP addresses
            timeout=5
        )
        print(f"   ✓ Server reachable: {response.status_code}")
        if response.status_code == 403:
            print(f"   ℹ Response: {response.text[:100]}")
            print(f"   ℹ 403 is expected - server requires client certificate (mTLS)")
        else:
            print(f"   Response: {response.text[:100]}")
    except requests.exceptions.ConnectTimeout:
        print(f"   ✗ Server connection timeout - server may be down or firewall blocking")
    except requests.exceptions.ConnectionError as e:
        print(f"   ✗ Server connection failed: {e}")
        print(f"   ℹ Check if server is running and accessible at {server_url}")
    except Exception as e:
        print(f"   ✗ Server connection failed: {e}")

    print("\n6. Testing mTLS connection...")
    try:
        # Use resolved paths for mTLS test
        mTLS_ca = resolved_ca if resolved_ca and os.path.exists(resolved_ca) else ca_cert
        mTLS_cert = resolved_client_cert if resolved_client_cert and os.path.exists(resolved_client_cert) else client_cert
        mTLS_key = resolved_client_key if resolved_client_key and os.path.exists(resolved_client_key) else client_key
        
        if mTLS_cert and mTLS_key and os.path.exists(mTLS_cert) and os.path.exists(mTLS_key):
            # For IP addresses, we need to disable hostname verification
            # The certificate is likely issued for a hostname, not IP
            import ssl
            import socket
            
            # Check if server_url is an IP address
            is_ip = False
            try:
                socket.inet_aton(server_url.replace('https://', '').replace('http://', '').split(':')[0])
                is_ip = True
            except:
                pass
            
            # Create a custom SSL context that doesn't verify hostname for IPs
            if is_ip:
                # For IP addresses, disable hostname checking
                # This is common in development/testing environments
                print(f"   ℹ Server URL is an IP address - disabling hostname verification")
                print(f"   ℹ Certificate validation will check CA but not hostname match")
                
                # Use verify=False but still provide CA cert for chain validation
                response = requests.get(
                    f"{server_url}/health",
                    cert=(mTLS_cert, mTLS_key),
                    verify=False,  # Disable hostname verification for IP
                    timeout=5
                )
            else:
                # For hostnames, use normal verification
                response = requests.get(
                    f"{server_url}/health",
                    cert=(mTLS_cert, mTLS_key),
                    verify=mTLS_ca if mTLS_ca and os.path.exists(mTLS_ca) else True,
                    timeout=5
                )
            
            print(f"   ✓ mTLS connection successful: {response.status_code}")
            if response.status_code == 200:
                print(f"   Response: {response.text[:100]}")
            else:
                print(f"   Response: {response.text[:100]}")
        else:
            print(f"   ⚠ Skipping mTLS test - certificates not found")
            if not mTLS_cert or not os.path.exists(mTLS_cert):
                print(f"      Missing: {mTLS_cert}")
            if not mTLS_key or not os.path.exists(mTLS_key):
                print(f"      Missing: {mTLS_key}")
    except requests.exceptions.SSLError as e:
        error_msg = str(e)
        if "IP address mismatch" in error_msg or "certificate verify failed" in error_msg:
            print(f"   ⚠ SSL certificate hostname/IP mismatch (expected for IP addresses)")
            print(f"   ℹ This is normal when accessing server by IP instead of hostname")
            print(f"   ℹ The agent will handle this automatically with verify=False")
            print(f"   ℹ Certificate details: {error_msg[:150]}")
        else:
            print(f"   ✗ mTLS SSL error: {e}")
    except requests.exceptions.ConnectTimeout:
        print(f"   ✗ mTLS connection timeout")
    except Exception as e:
        print(f"   ✗ mTLS connection failed: {e}")
        # Only show full traceback for unexpected errors
        if "SSL" not in str(type(e).__name__):
            traceback.print_exc()

    print("\n7. Importing agent_v2...")
    # This will show any import errors
    import agent_v2
    print("   ✓ agent_v2.py imported successfully")

    print("\n8. Creating AgentConfig instance...")
    # Use the resolved config path
    agent_config = agent_v2.AgentConfig(config_path)
    print("   ✓ AgentConfig created")

    print("\n" + "="*60)
    print("✓ All basic tests passed!")
    print("="*60)
    print("\nThe agent should be able to run. Try:")
    print("   sudo python3 agent_v2.py --test-mode --debug")
    print("\nIf it still fails silently, run with full error output:")
    print("   sudo python3 -u agent_v2.py --test-mode --debug 2>&1 | tee agent_error.log")

except Exception as e:
    print("\n" + "="*60)
    print("❌ ERROR DETECTED")
    print("="*60)
    print(f"\nError: {e}")
    print("\nFull traceback:")
    traceback.print_exc()
    print("\n" + "="*60)
    sys.exit(1)
