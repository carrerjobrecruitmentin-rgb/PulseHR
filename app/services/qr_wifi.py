import base64
import hashlib
import hmac
import io
import ipaddress
import json
import secrets
import socket
import time
from typing import Any, Dict, Optional, Tuple

import qrcode
from fastapi import Request

from app.config import get_settings
from app.models import WifiConfig


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(val: str) -> bytes:
    padding = "=" * (-len(val) % 4)
    return base64.urlsafe_b64decode(val + padding)


def generate_qr_token(ssid_name: str = "maze 5g", ttl_seconds: Optional[int] = None) -> Dict[str, Any]:
    settings = get_settings()
    ttl = ttl_seconds or settings.qr_token_ttl_seconds
    now = int(time.time())
    payload = {
        "jti": secrets.token_hex(6),
        "iat": now,
        "exp": now + ttl,
        "ssid": ssid_name,
    }
    payload_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    sig = hmac.new(
        settings.secret_key.encode("utf-8"),
        payload_b64.encode("utf-8"),
        hashlib.sha256,
    ).digest()
    token = f"{payload_b64}.{_b64url_encode(sig)}"
    return {
        "token": token,
        "jti": payload["jti"],
        "issued_at": now,
        "expires_at": payload["exp"],
        "ttl_seconds": ttl,
        "ssid": ssid_name,
    }


def verify_qr_token(token: str) -> Tuple[bool, Optional[Dict[str, Any]], str]:
    settings = get_settings()
    if not token or "." not in token:
        return False, None, "Malformed QR attendance token."

    try:
        payload_b64, sig_b64 = token.split(".", 1)
        expected_sig = hmac.new(
            settings.secret_key.encode("utf-8"),
            payload_b64.encode("utf-8"),
            hashlib.sha256,
        ).digest()
        provided_sig = _b64url_decode(sig_b64)
        if not hmac.compare_digest(expected_sig, provided_sig):
            return False, None, "Invalid QR signature. Please scan the live kiosk QR code."

        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
        now = int(time.time())
        if int(payload.get("exp", 0)) < now:
            return False, payload, "QR code expired. Please scan the refreshed QR code on screen."
        return True, payload, "Valid QR token"
    except Exception:
        return False, None, "Unable to decode QR attendance token."


def generate_qr_png_base64(content: str) -> str:
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=8,
        border=2,
    )
    qr.add_data(content)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#0f172a", back_color="#ffffff")
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def get_local_lan_ip() -> str:
    """Detect the host machine's active LAN IP (e.g. 192.168.1.12 on maze 5g)."""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.settimeout(0.3)
        sock.connect(("8.8.8.8", 80))
        ip = sock.getsockname()[0]
        sock.close()
        return ip
    except Exception:
        return "127.0.0.1"


def get_client_ip(request: Request) -> str:
    """Extract client IP accurately behind reverse proxies (Render/Railway/Nginx) or LAN."""
    for header in ("cf-connecting-ip", "x-real-ip", "x-forwarded-for"):
        raw = request.headers.get(header)
        if raw:
            # X-Forwarded-For can be "client_ip, proxy1, proxy2"
            first_ip = raw.split(",")[0].strip()
            if first_ip:
                return first_ip
    if request.client and request.client.host:
        return request.client.host
    return "127.0.0.1"


def resolve_public_base_url(request: Request) -> str:
    settings = get_settings()
    if settings.public_base_url.strip():
        return settings.public_base_url.strip().rstrip("/")

    host = request.headers.get("host", "localhost:8000")
    scheme = request.headers.get("x-forwarded-proto") or request.url.scheme or "http"
    # Replace localhost/127.0.0.1 with the machine's LAN IP so mobile phones on maze 5g can scan & open the URL
    if host.startswith("localhost") or host.startswith("127.0.0.1"):
        port = host.split(":")[1] if ":" in host else "8000"
        lan_ip = get_local_lan_ip()
        if lan_ip and not lan_ip.startswith("127."):
            return f"{scheme}://{lan_ip}:{port}"
    return f"{scheme}://{host}"


def verify_wifi_network(request: Request, wifi_config: WifiConfig) -> Dict[str, Any]:
    """
    Verify whether the scanning mobile device is connected to the authorized office Wi-Fi
    (temporary Wi-Fi: maze 5g / maze 5) by matching client IP against allowed LAN subnets
    (when hosted on office LAN) or allowed office router public IPs (when cloud hosted).
    """
    client_ip_str = get_client_ip(request)
    try:
        client_ip = ipaddress.ip_address(client_ip_str)
    except ValueError:
        return {
            "verified": False,
            "client_ip": client_ip_str,
            "matched_rule": "",
            "ssid_name": wifi_config.ssid_name,
            "alias_name": wifi_config.alias_name,
            "reason": f"Unrecognized client IP address: {client_ip_str}",
        }

    # 1. Check allowed LAN subnets (e.g. 192.168.1.0/24 for maze 5g)
    subnets = [s.strip() for s in (wifi_config.allowed_subnets or "").split(",") if s.strip()]
    for cidr in subnets:
        try:
            network = ipaddress.ip_network(cidr, strict=False)
            if client_ip in network:
                return {
                    "verified": True,
                    "client_ip": client_ip_str,
                    "matched_rule": f"LAN Subnet ({cidr})",
                    "ssid_name": wifi_config.ssid_name,
                    "alias_name": wifi_config.alias_name,
                    "reason": f"Connected via company Wi-Fi '{wifi_config.ssid_name}' ({cidr}).",
                }
        except ValueError:
            continue

    # 2. Check allowed office router Public IPs or CIDRs (used when hosted on Render/Railway/Cloud)
    public_ips = [p.strip() for p in (wifi_config.allowed_public_ips or "").split(",") if p.strip()]
    for allowed_entry in public_ips:
        if client_ip_str == allowed_entry:
            return {
                "verified": True,
                "client_ip": client_ip_str,
                "matched_rule": f"Office Router Public IP ({allowed_entry})",
                "ssid_name": wifi_config.ssid_name,
                "alias_name": wifi_config.alias_name,
                "reason": f"Connected via company Wi-Fi '{wifi_config.ssid_name}' gateway ({allowed_entry}).",
            }
        try:
            net = ipaddress.ip_network(allowed_entry, strict=False)
            if client_ip in net:
                return {
                    "verified": True,
                    "client_ip": client_ip_str,
                    "matched_rule": f"Office Public CIDR ({allowed_entry})",
                    "ssid_name": wifi_config.ssid_name,
                    "alias_name": wifi_config.alias_name,
                    "reason": f"Connected via company Wi-Fi '{wifi_config.ssid_name}' ({allowed_entry}).",
                }
        except ValueError:
            continue

    # 3. If strict_mode is disabled, permit with warning
    if not wifi_config.strict_mode:
        return {
            "verified": True,
            "client_ip": client_ip_str,
            "matched_rule": "Non-strict mode (warning only)",
            "ssid_name": wifi_config.ssid_name,
            "alias_name": wifi_config.alias_name,
            "reason": f"Wi-Fi strict mode is OFF; allowed IP {client_ip_str}.",
        }

    return {
        "verified": False,
        "client_ip": client_ip_str,
        "matched_rule": "",
        "ssid_name": wifi_config.ssid_name,
        "alias_name": wifi_config.alias_name,
        "reason": (
            f"Wi-Fi check failed. Your IP ({client_ip_str}) is not on company Wi-Fi "
            f"'{wifi_config.ssid_name}' / '{wifi_config.alias_name}'. Connect your mobile to "
            f"'{wifi_config.ssid_name}' and scan again."
        ),
    }
