import os
import json
from pathlib import Path
from typing import Any
import httpx
from http.cookiejar import CookieJar
from dotenv import load_dotenv
import re

load_dotenv()

SAP_HOST = os.getenv("SAP_HOST", "")
SAP_PORT = os.getenv("SAP_PORT", "443")
SAP_USERNAME = os.getenv("SAP_USERNAME", "")
SAP_PASSWORD = os.getenv("SAP_PASSWORD", "")
SAP_SSL_CERT = os.getenv("SAP_SSL_CERT", None)
SAP_CLIENT = os.getenv("SAP_CLIENT", "300")

BASE_URL = f"https://{SAP_HOST}:{SAP_PORT}"

_cookies = CookieJar()


def get_odata_client() -> httpx.Client:
    cert = SAP_SSL_CERT if SAP_SSL_CERT else None
    verify = cert if cert else True
    return httpx.Client(
        auth=(SAP_USERNAME, SAP_PASSWORD),
        verify=verify,
        timeout=30.0,
        follow_redirects=True,
        cookies=_cookies
    )


def _fetch_csrf_token(client: httpx.Client, endpoint: str) -> str:
    headers = {"X-CSRF-Token": "Fetch"}
    response = client.get(endpoint, headers=headers)
    return response.headers.get("x-csrf-token", "")


def _parse_xml_response(response: httpx.Response) -> dict[str, Any]:
    content_type = response.headers.get("content-type", "")
    if "xml" in content_type.lower():
        return {"_xml": response.text}
    try:
        return response.json()
    except Exception:
        return {"_xml": response.text}


def query_user_details(username: str) -> dict[str, Any]:
    service_url = f"{BASE_URL}/sap/opu/odata/sap/ZSGA_USER_DETAILS_300_SRV"
    endpoint = f"{service_url}/UserDetailsSet(Username='{username}')"

    try:
        with get_odata_client() as client:
            response = client.get(endpoint)
    except httpx.RequestError as e:
        return {"error": "ConnectionError", "details": str(e)}

    if response.status_code == 200:
        raw = _parse_xml_response(response)
        if "_xml" in raw:
            return _parse_atom_xml_address(raw["_xml"])
        address = raw.get("d", {}).get("Address", {})
        return _format_address_response(address)
    elif response.status_code == 404:
        return {"error": "UserNotFound", "details": f"User '{username}' not found"}
    else:
        try:
            error_data = response.json()
            return {"error": error_data.get("error", {}).get("message", f"HTTP {response.status_code}"), "details": error_data.get("error", {}).get("innererror", "")}
        except Exception:
            return {"error": "UnknownError", "details": f"HTTP {response.status_code}: {response.text[:200]}"}


def _parse_atom_xml_address(xml_content: str) -> str:
    fields = {}
    patterns = {
        "Fullname": r"<d:Fullname>([^<]*)</d:Fullname>",
        "Title": r"<d:Title>([^<]*)</d:Title>",
        "Name": r"<d:Name>([^<]*)</d:Name>",
        "Lastname": r"<d:Lastname>([^<]*)</d:Lastname>",
        "EMail": r"<d:EMail>([^<]*)</d:EMail>",
        "City": r"<d:City>([^<]*)</d:City>",
        "Country": r"<d:Country>([^<]*)</d:Country>",
        "Region": r"<d:Region>([^<]*)</d:Region>",
        "Tel1Numbr": r"<d:Tel1Numbr>([^<]*)</d:Tel1Numbr>",
    }
    for key, pattern in patterns.items():
        match = re.search(pattern, xml_content)
        if match:
            fields[key] = match.group(1)
    return _format_address_response(fields)


def _format_address_response(address: dict[str, Any]) -> str:
    fields = [
        ("Full Name", address.get("Fullname", "")),
        ("Title", address.get("Title", "")),
        ("First Name", address.get("Name", "")),
        ("Last Name", address.get("Lastname", "")),
        ("Email", address.get("EMail", "")),
        ("City", address.get("City", "")),
        ("Country", address.get("Country", "")),
        ("Region", address.get("Region", "")),
        ("Phone Number", address.get("Tel1Numbr", "")),
    ]
    readable = ", ".join(f"{label}: {value}" for label, value in fields if value)
    return readable if readable else "No address information available"


def assign_role(username: str, role_id: str, start_date: str, end_date: str) -> dict[str, Any]:
    service_url = f"{BASE_URL}/sap/opu/odata/sap/ZSGA_USER_ASSIGN_ROLE_300_SRV"
    endpoint = f"{service_url}/UserAssignRoleSet(Username='{username}')?sap-user={SAP_USERNAME}&sap-password={SAP_PASSWORD}&sap-client={SAP_CLIENT}"

    payload = {
        "Argname": role_id,
        "Fromdat": start_date,
        "Todat": end_date
    }

    try:
        client = get_odata_client()
        try:
            csrf_token = _fetch_csrf_token(client, service_url)

            headers = {
                "Content-Type": "application/json",
                "X-CSRF-Token": csrf_token
            }

            response = client.put(endpoint, json=payload, headers=headers)
        finally:
            client.close()
    except httpx.RequestError as e:
        return {"error": "ConnectionError", "details": str(e)}

    if response.status_code in (200, 204):
        return {"success": True, "message": f"Role '{role_id}' assigned to user '{username}' successfully"}
    elif response.status_code == 400:
        try:
            error_data = response.json()
            msg = error_data.get("error", {}).get("message", str(error_data))
            if "ya existe" in msg.lower() or "already" in msg.lower() or "exists" in msg.lower():
                return {"error": "RoleAlreadyAssigned", "details": "Rol ya asignado a este usuario"}
            if "no existe" in msg.lower() or "does not exist" in msg.lower():
                return {"error": "RoleNotFound", "details": f"El rol '{role_id}' no existe en el sistema SAP"}
            return {"error": "BadRequest", "details": msg}
        except Exception:
            return {"error": "BadRequest", "details": response.text[:500]}
    elif response.status_code == 401:
        return {"error": "AuthenticationError", "details": "Invalid SAP credentials"}
    elif response.status_code == 403:
        if "CSRF" in response.text.upper():
            return {"error": "CSRFError", "details": "CSRF token validation failed - check SAP session permissions"}
        return {"error": "AuthorizationError", "details": "Insufficient permissions to assign roles"}
    else:
        try:
            error_data = response.json()
            return {"error": error_data.get("error", {}).get("message", f"HTTP {response.status_code}"), "details": error_data.get("error", {}).get("innererror", "")}
        except Exception:
            return {"error": "UnknownError", "details": f"HTTP {response.status_code}: {response.text[:500]}"}


def list_roles() -> list[dict[str, Any]]:
    roles_file = Path(__file__).parent.parent / "roles.json"
    if not roles_file.exists():
        return []
    with open(roles_file, "r", encoding="utf-8") as f:
        return json.load(f)


def search_roles_by_text(query: str, top_k: int = 3) -> list[dict[str, Any]]:
    roles = list_roles()
    query_lower = query.lower()
    scored = []
    keywords_map = {
        "mm": "S4_MM_USER",
        "material": "S4_MM_USER",
        "purchase": "S4_MM_USER",
        "vendor": "S4_MM_USER",
        "sd": "S4_SD_USER",
        "sales": "S4_SD_USER",
        "distribution": "S4_SD_USER",
        "fi": "S4_FI_USER",
        "finance": "S4_FI_USER",
        "accounting": "S4_FI_USER",
        "financial": "S4_FI_USER",
        "pp": "S4_PP_USER",
        "production": "S4_PP_USER",
        "planning": "S4_PP_USER",
        "co": "S4_CO_USER",
        "controlling": "S4_CO_USER",
        "cost": "S4_CO_USER",
    }
    matched_ids = set()
    for keyword, role_id in keywords_map.items():
        if keyword in query_lower:
            matched_ids.add(role_id)

    if matched_ids:
        for role in roles:
            if role["role_id"] in matched_ids:
                scored.append({**role, "score": 0.0})
        scored.sort(key=lambda x: x["role_id"])
        return scored[:top_k]

    for role in roles:
        scored.append({**role, "score": 1.0})
    return scored[:top_k]