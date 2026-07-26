"""Students resource — /students

POST : create a student under the calling coach
GET  : list the calling coach's students (via the Users byCoach GSI)

The coach is identified by the Cognito `sub` claim, so every operation is
automatically scoped to the authenticated coach — a coach can only ever create
or read students under their own id.
"""
import json
import os
import time
import uuid

import boto3
from boto3.dynamodb.conditions import Key

from common.auth import coach_id_from_event
from common.responses import json_response, error

_table = None


def _users_table():
    # Lazy init so importing the module never triggers AWS credential/client
    # setup — keeps unit tests (moto) and cold imports clean.
    global _table
    if _table is None:
        _table = boto3.resource("dynamodb").Table(os.environ["USERS_TABLE"])
    return _table


def handler(event, _context):
    coach_id = coach_id_from_event(event)
    if not coach_id:
        return error(401, "Unauthorized")

    method = event.get("httpMethod")
    if method == "POST":
        return _create_student(event, coach_id)
    if method == "GET":
        return _list_students(coach_id)
    return error(405, f"Method {method} not allowed")


def _create_student(event, coach_id: str):
    try:
        payload = json.loads(event.get("body") or "{}")
    except json.JSONDecodeError:
        return error(400, "Invalid JSON body")

    name = (payload.get("name") or "").strip()
    if not name:
        return error(400, "`name` is required")

    user_id = f"u_{uuid.uuid4().hex[:12]}"
    item = {
        "userId": user_id,
        "roles": ["student"],
        "coachId": coach_id,
        "name": name,
        "email": payload.get("email"),
        "goal": payload.get("goal"),
        "profile": payload.get("profile") or {},
        "notifications": payload.get("notifications") or {"sessionReminders": False},
        "createdAt": int(time.time()),
    }
    # DynamoDB rejects None; drop unset optional attributes.
    item = {k: v for k, v in item.items() if v is not None}

    _users_table().put_item(Item=item)
    return json_response(201, item)


def _list_students(coach_id: str):
    resp = _users_table().query(
        IndexName="byCoach",
        KeyConditionExpression=Key("coachId").eq(coach_id),
    )
    return json_response(200, {"students": resp.get("Items", [])})
