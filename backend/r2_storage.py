"""Lightweight zero-dependency Cloudflare R2 (S3-compatible AWS SigV4) client.

Uses only stdlib (`hmac`, `hashlib`, `datetime`, `xml.etree.ElementTree`) + `httpx`
so it works identically on Local Desktop, Laptop, and Streamlit Community Cloud
without adding `boto3` to requirements.txt!
"""
from __future__ import annotations

import datetime as _dt
import email.utils as _email_utils
import hashlib
import hmac
import os
import urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

import httpx

_ROOT = Path(__file__).resolve().parent.parent
_CLOCK_OFFSET_SEC: float = 0.0
_CLOCK_SYNCED: bool = False


def _load_env_fallback() -> dict[str, str]:
    vals: dict[str, str] = {}
    env_p = _ROOT / ".env"
    if env_p.exists():
        for ln in env_p.read_text(encoding="utf-8", errors="ignore").splitlines():
            ln = ln.strip()
            if not ln or ln.startswith("#") or "=" not in ln:
                continue
            k, v = ln.split("=", 1)
            vals[k.strip()] = v.strip().strip('"').strip("'")
    return vals


def get_r2_config() -> dict[str, str]:
    """Return R2 credentials from env / st.secrets / .env without ever logging secrets."""
    env_fb = _load_env_fallback()

    def _get(name: str) -> str:
        val = os.environ.get(name, "").strip()
        if val:
            return val
        try:
            import streamlit as st
            sval = st.secrets.get(name, "")
            if isinstance(sval, str) and sval.strip():
                return sval.strip()
        except Exception:
            pass
        return env_fb.get(name, "").strip()

    acct = _get("CLOUDFLARE_ACCOUNT_ID")
    ak = _get("CLOUDFLARE_R2_ACCESS_KEY")
    sk = _get("CLOUDFLARE_R2_SECRET_KEY")
    bucket = _get("CLOUDFLARE_R2_BUCKET") or "nanopro-reels"
    return {
        "account_id": acct,
        "access_key": ak,
        "secret_key": sk,
        "bucket": bucket,
        "host": f"{acct}.r2.cloudflarestorage.com" if acct else "",
    }


def is_r2_configured() -> bool:
    c = get_r2_config()
    return bool(c["account_id"] and c["access_key"] and c["secret_key"] and c["bucket"])


def _hmac_sha256(key: bytes, msg: str) -> bytes:
    return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()


def _utc_now(cfg: dict[str, str] | None = None) -> _dt.datetime:
    """Return UTC time corrected by Cloudflare's HTTP Date header so PC clock skew never causes 403."""
    global _CLOCK_OFFSET_SEC, _CLOCK_SYNCED
    if not _CLOCK_SYNCED and cfg and cfg.get("host"):
        try:
            with httpx.Client(timeout=5.0) as client:
                r = client.head(f"https://{cfg['host']}/")
                d_hdr = r.headers.get("date")
                if d_hdr:
                    server_dt = _email_utils.parsedate_to_datetime(d_hdr)
                    local_dt = _dt.datetime.now(_dt.timezone.utc)
                    diff = (server_dt - local_dt).total_seconds()
                    if abs(diff) > 60:
                        _CLOCK_OFFSET_SEC = diff
        except Exception:
            pass
        _CLOCK_SYNCED = True
    return _dt.datetime.now(_dt.timezone.utc) + _dt.timedelta(seconds=_CLOCK_OFFSET_SEC)


def _sign_headers(
    method: str,
    bucket: str,
    key: str,
    cfg: dict[str, str],
    query: str = "",
    payload_hash: str | None = None,
    content_type: str = "",
) -> tuple[str, dict[str, str]]:
    now = _utc_now(cfg)
    amz_date = now.strftime("%Y%m%dT%H%M%SZ")
    date_stamp = now.strftime("%Y%m%d")
    region = "auto"
    service = "s3"

    host = cfg["host"]
    clean_key = key.lstrip("/")
    enc_key = urllib.parse.quote(clean_key, safe="/-_.~")
    canonical_uri = f"/{bucket}/{enc_key}" if clean_key else f"/{bucket}"
    url = f"https://{host}{canonical_uri}" + (f"?{query}" if query else "")

    p_hash = payload_hash or "UNSIGNED-PAYLOAD"
    headers_map = {
        "host": host,
        "x-amz-content-sha256": p_hash,
        "x-amz-date": amz_date,
    }
    if content_type:
        headers_map["content-type"] = content_type

    sorted_names = sorted(headers_map.keys())
    canonical_headers = "".join(f"{k}:{headers_map[k]}\n" for k in sorted_names)
    signed_headers = ";".join(sorted_names)
    canonical_req = "\n".join([
        method.upper(),
        canonical_uri,
        query,
        canonical_headers,
        signed_headers,
        p_hash,
    ])
    cred_scope = f"{date_stamp}/{region}/{service}/aws4_request"
    string_to_sign = "\n".join([
        "AWS4-HMAC-SHA256",
        amz_date,
        cred_scope,
        hashlib.sha256(canonical_req.encode("utf-8")).hexdigest(),
    ])
    k_date = _hmac_sha256(("AWS4" + cfg["secret_key"]).encode("utf-8"), date_stamp)
    k_region = _hmac_sha256(k_date, region)
    k_service = _hmac_sha256(k_region, service)
    k_signing = _hmac_sha256(k_service, "aws4_request")
    sig = hmac.new(k_signing, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()

    auth = (
        f"AWS4-HMAC-SHA256 Credential={cfg['access_key']}/{cred_scope}, "
        f"SignedHeaders={signed_headers}, Signature={sig}"
    )
    req_headers = {
        "Authorization": auth,
        "x-amz-content-sha256": p_hash,
        "x-amz-date": amz_date,
    }
    if content_type:
        req_headers["Content-Type"] = content_type
    return url, req_headers


def r2_put(key: str, data: bytes, content_type: str = "application/octet-stream", timeout: float = 45.0) -> bool:
    if not is_r2_configured():
        return False
    cfg = get_r2_config()
    p_hash = hashlib.sha256(data).hexdigest()
    url, headers = _sign_headers("PUT", cfg["bucket"], key, cfg, payload_hash=p_hash, content_type=content_type)
    try:
        with httpx.Client(timeout=timeout) as client:
            resp = client.put(url, headers=headers, content=data)
            return resp.status_code in (200, 201, 204)
    except Exception:
        return False


def r2_get(key: str, timeout: float = 45.0) -> bytes | None:
    if not is_r2_configured():
        return None
    cfg = get_r2_config()
    url, headers = _sign_headers("GET", cfg["bucket"], key, cfg, payload_hash=hashlib.sha256(b"").hexdigest())
    try:
        with httpx.Client(timeout=timeout) as client:
            resp = client.get(url, headers=headers)
            if resp.status_code == 200:
                return resp.content
            return None
    except Exception:
        return None


def r2_head(key: str, timeout: float = 15.0) -> dict[str, Any] | None:
    if not is_r2_configured():
        return None
    cfg = get_r2_config()
    url, headers = _sign_headers("HEAD", cfg["bucket"], key, cfg, payload_hash=hashlib.sha256(b"").hexdigest())
    try:
        with httpx.Client(timeout=timeout) as client:
            resp = client.head(url, headers=headers)
            if resp.status_code == 200:
                return {
                    "size": int(resp.headers.get("content-length", "0") or 0),
                    "etag": resp.headers.get("etag", "").strip('"'),
                }
            return None
    except Exception:
        return None


def r2_delete(key: str, timeout: float = 20.0) -> bool:
    if not is_r2_configured():
        return False
    cfg = get_r2_config()
    url, headers = _sign_headers("DELETE", cfg["bucket"], key, cfg, payload_hash=hashlib.sha256(b"").hexdigest())
    try:
        with httpx.Client(timeout=timeout) as client:
            resp = client.delete(url, headers=headers)
            return resp.status_code in (200, 202, 204, 404)
    except Exception:
        return False


def r2_list(prefix: str = "", timeout: float = 20.0) -> list[dict[str, Any]]:
    if not is_r2_configured():
        return []
    cfg = get_r2_config()
    params = [("list-type", "2")]
    if prefix:
        params.append(("prefix", prefix))
    params.sort(key=lambda kv: kv[0])
    query = urllib.parse.urlencode(params, quote_via=urllib.parse.quote)
    url, headers = _sign_headers("GET", cfg["bucket"], "", cfg, query=query, payload_hash=hashlib.sha256(b"").hexdigest())
    try:
        with httpx.Client(timeout=timeout) as client:
            resp = client.get(url, headers=headers)
            if resp.status_code != 200:
                return []
            root = ET.fromstring(resp.text)
            ns = {"s3": "http://s3.amazonaws.com/doc/2006-03-01/"}
            out: list[dict[str, Any]] = []
            for item in root.findall(".//s3:Contents", ns) or root.findall(".//Contents"):
                k_el = item.find("s3:Key", ns) if item.find("s3:Key", ns) is not None else item.find("Key")
                s_el = item.find("s3:Size", ns) if item.find("s3:Size", ns) is not None else item.find("Size")
                if k_el is not None and k_el.text:
                    out.append({"key": k_el.text, "size": int((s_el.text if s_el is not None else "0") or 0)})
            return out
    except Exception:
        return []
