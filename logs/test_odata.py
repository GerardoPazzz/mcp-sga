import os
import sys
from dotenv import load_dotenv
load_dotenv()

print("=" * 50)
print("TESTING SAP CONNECTIVITY")
print("=" * 50)

print(f"\n1. ENV VARS:")
print(f"   SAP_HOST: {os.getenv('SAP_HOST')}")
print(f"   SAP_PORT: {os.getenv('SAP_PORT')}")
print(f"   SAP_USERNAME: {os.getenv('SAP_USERNAME')}")
print(f"   SAP_SSL_CERT: {os.getenv('SAP_SSL_CERT') or '(not set - using system CA)'}")

print(f"\n2. TESTING HTTP CONNECTION TO SAP...")
try:
    import httpx
    from urllib3.exceptions import InsecureRequestWarning
    import warnings
    warnings.filterwarnings('ignore', category=InsecureRequestWarning)

    host = os.getenv("SAP_HOST")
    port = os.getenv("SAP_PORT")
    username = os.getenv("SAP_USERNAME")
    password = os.getenv("SAP_PASSWORD")
    ssl_cert = os.getenv("SAP_SSL_CERT")

    url = f"https://{host}:{port}/sap/opu/odata/sap/ZSGA_USER_DETAILS_300_SRV/UserDetailsSet(Username='{username}')"
    print(f"   URL: {url}")

    verify = ssl_cert if ssl_cert else True
    with httpx.Client(auth=(username, password), verify=verify, timeout=15.0) as client:
        response = client.get(url)
        print(f"   Status: {response.status_code}")
        print(f"   Response headers: {dict(response.headers)}")
        print(f"   Raw response (first 500 chars): {response.text[:500]}")
except Exception as e:
    print(f"   ERROR: {type(e).__name__}: {e}")

print(f"\n3. TESTING query_user FUNCTION (MCP OData)...")
try:
    from mcp_sga import sap_odata
    result = sap_odata.query_user_details("rodrigo")
    print(f"   Result type: {type(result)}")
    if isinstance(result, dict) and "error" in result:
        print(f"   ERROR: {result}")
    else:
        print(f"   SUCCESS: {result}")
except Exception as e:
    print(f"   ERROR: {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 50)
print("TEST COMPLETE")
print("=" * 50)