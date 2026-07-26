"""Shared helpers for building API Gateway (proxy integration) responses."""
import json
from decimal import Decimal


def _default(o):
    # DynamoDB returns numbers as Decimal; render them as JSON numbers.
    if isinstance(o, Decimal):
        return int(o) if o % 1 == 0 else float(o)
    raise TypeError(f"Object of type {type(o).__name__} is not JSON serializable")


def json_response(status_code: int, body) -> dict:
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            # CORS is also handled at the API Gateway layer; this covers the
            # actual (non-preflight) response for browser clients.
            "Access-Control-Allow-Origin": "*",
        },
        "body": json.dumps(body, default=_default),
    }


def error(status_code: int, message: str) -> dict:
    return json_response(status_code, {"message": message})