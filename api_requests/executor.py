import json
import re
import time
from urllib.parse import urlencode, urlparse, urlunparse, parse_qsl

import requests as http_client

VAR_PATTERN = re.compile(r"\{\{\s*([A-Za-z0-9_.-]+)\s*\}\}")


def substitute_variables(text, env_vars):
    if not text or not isinstance(text, str) or not env_vars:
        return text

    def _replace(match):
        key = match.group(1)
        return str(env_vars.get(key, match.group(0)))

    return VAR_PATTERN.sub(_replace, text)


def validate_http_url(url):
    if not url or not isinstance(url, str):
        return False
    parsed = urlparse(url.strip())
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def build_final_url(base_url, query_params):
    parsed = urlparse(base_url.strip())
    existing_params = parse_qsl(parsed.query, keep_blank_values=True)
    extra_params = [
        (str(k), str(v))
        for k, v in query_params
        if k
    ]
    combined = existing_params + extra_params
    new_query = urlencode(combined)
    return urlunparse(
        (parsed.scheme, parsed.netloc, parsed.path, parsed.params, new_query, parsed.fragment)
    )


def execute_http_request(payload, env_vars=None):
    env_vars = env_vars or {}
    method = (payload.get("method") or "GET").upper()
    if method not in ("GET", "POST", "PUT", "PATCH", "DELETE"):
        return {"validation_error": "Unsupported HTTP method."}

    raw_url = (payload.get("url") or "").strip()
    resolved_base_url = substitute_variables(raw_url, env_vars)
    if not validate_http_url(resolved_base_url):
        return {"validation_error": "Please enter a valid API URL."}

    # Query params
    raw_params = payload.get("query_params") or []
    param_pairs = []
    for item in raw_params:
        if item.get("enabled", True) and str(item.get("key", "")).strip():
            k = substitute_variables(str(item["key"]).strip(), env_vars)
            v = substitute_variables(str(item.get("value", "")), env_vars)
            param_pairs.append((k, v))

    # Headers
    raw_headers = payload.get("headers") or []
    headers_dict = {}
    for item in raw_headers:
        if item.get("enabled", True) and str(item.get("key", "")).strip():
            k = substitute_variables(str(item["key"]).strip(), env_vars)
            v = substitute_variables(str(item.get("value", "")), env_vars)
            headers_dict[k] = v

    # Auth
    auth_type = payload.get("auth_type") or "none"
    auth_config = payload.get("auth_config") or {}
    if auth_type == "bearer":
        token = substitute_variables(str(auth_config.get("token", "")).strip(), env_vars)
        if token:
            headers_dict["Authorization"] = f"Bearer {token}"
    elif auth_type == "api_key":
        key = substitute_variables(str(auth_config.get("key", "")).strip(), env_vars)
        val = substitute_variables(str(auth_config.get("value", "")).strip(), env_vars)
        location = auth_config.get("location", "header")
        if key:
            if location == "query":
                param_pairs.append((key, val))
            else:
                headers_dict[key] = val

    final_url = build_final_url(resolved_base_url, param_pairs)

    # Body
    body_type = payload.get("body_type") or "none"
    body_content = payload.get("body_content") or ""
    request_kwargs = {
        "headers": headers_dict,
        "timeout": 20,
        "allow_redirects": True,
    }

    if method in ("POST", "PUT", "PATCH", "DELETE") and body_type != "none":
        if body_type == "json":
            resolved_body = substitute_variables(body_content, env_vars)
            if resolved_body.strip():
                try:
                    json.loads(resolved_body)
                except json.JSONDecodeError:
                    return {"validation_error": "Request body contains invalid JSON."}
                if not any(k.lower() == "content-type" for k in headers_dict):
                    headers_dict["Content-Type"] = "application/json"
                request_kwargs["data"] = resolved_body.encode("utf-8")
        elif body_type == "form_data":
            try:
                items = json.loads(body_content) if isinstance(body_content, str) and body_content.strip() else []
            except json.JSONDecodeError:
                items = []
            form_dict = {}
            for item in items:
                if item.get("enabled", True) and str(item.get("key", "")).strip():
                    fk = substitute_variables(str(item["key"]).strip(), env_vars)
                    fv = substitute_variables(str(item.get("value", "")), env_vars)
                    form_dict[fk] = fv
            request_kwargs["data"] = form_dict

    start = time.perf_counter()
    try:
        resp = http_client.request(method, final_url, **request_kwargs)
        elapsed_ms = int((time.perf_counter() - start) * 1000)
        raw_bytes = resp.content or b""
        size_bytes = len(raw_bytes)
        body_text = resp.text

        is_json = False
        formatted_body = body_text
        try:
            parsed_json = resp.json()
            formatted_body = json.dumps(parsed_json, indent=2, ensure_ascii=False)
            is_json = True
        except ValueError:
            pass

        return {
            "resolved_url": final_url,
            "status_code": resp.status_code,
            "status_text": resp.reason or "",
            "execution_time_ms": elapsed_ms,
            "response_size_bytes": size_bytes,
            "response_headers": dict(resp.headers),
            "response_body": formatted_body,
            "is_json": is_json,
            "error_message": "",
        }
    except http_client.exceptions.Timeout:
        elapsed_ms = int((time.perf_counter() - start) * 1000)
        return {
            "resolved_url": final_url,
            "status_code": None,
            "status_text": "Timeout",
            "execution_time_ms": elapsed_ms,
            "response_size_bytes": 0,
            "response_headers": {},
            "response_body": "",
            "is_json": False,
            "error_message": "Request timed out after 20 seconds.",
        }
    except http_client.exceptions.ConnectionError:
        elapsed_ms = int((time.perf_counter() - start) * 1000)
        return {
            "resolved_url": final_url,
            "status_code": None,
            "status_text": "Connection Error",
            "execution_time_ms": elapsed_ms,
            "response_size_bytes": 0,
            "response_headers": {},
            "response_body": "",
            "is_json": False,
            "error_message": "Unable to connect to the requested API.",
        }
    except http_client.exceptions.RequestException as exc:
        elapsed_ms = int((time.perf_counter() - start) * 1000)
        return {
            "resolved_url": final_url,
            "status_code": None,
            "status_text": "Request Error",
            "execution_time_ms": elapsed_ms,
            "response_size_bytes": 0,
            "response_headers": {},
            "response_body": "",
            "is_json": False,
            "error_message": f"Request failed: {exc}",
        }
