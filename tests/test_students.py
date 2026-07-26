import json

import boto3
import pytest
from moto import mock_aws

TABLE_NAME = "FitCheck-Users"


@pytest.fixture
def users_table(monkeypatch):
    with mock_aws():
        ddb = boto3.resource("dynamodb", region_name="us-west-2")
        table = ddb.create_table(
            TableName=TABLE_NAME,
            KeySchema=[{"AttributeName": "userId", "KeyType": "HASH"}],
            AttributeDefinitions=[
                {"AttributeName": "userId", "AttributeType": "S"},
                {"AttributeName": "coachId", "AttributeType": "S"},
            ],
            GlobalSecondaryIndexes=[
                {
                    "IndexName": "byCoach",
                    "KeySchema": [{"AttributeName": "coachId", "KeyType": "HASH"}],
                    "Projection": {"ProjectionType": "ALL"},
                }
            ],
            BillingMode="PAY_PER_REQUEST",
        )
        monkeypatch.setenv("USERS_TABLE", TABLE_NAME)

        # Reset the handler's lazily-cached table so it binds to the mock.
        import handlers.students as students

        students._table = None
        yield table


def make_event(method, coach_id=None, body=None):
    ctx = {}
    if coach_id is not None:
        ctx = {"authorizer": {"claims": {"sub": coach_id}}}
    return {
        "httpMethod": method,
        "requestContext": ctx,
        "body": json.dumps(body) if body is not None else None,
    }


def test_create_student_returns_201_and_scopes_to_coach(users_table):
    from handlers.students import handler

    resp = handler(make_event("POST", "u_coach1", {"name": "Alice", "goal": "5k"}), None)
    assert resp["statusCode"] == 201
    item = json.loads(resp["body"])
    assert item["name"] == "Alice"
    assert item["coachId"] == "u_coach1"
    assert item["roles"] == ["student"]
    assert item["userId"].startswith("u_")


def test_create_requires_name(users_table):
    from handlers.students import handler

    resp = handler(make_event("POST", "u_coach1", {"goal": "no name"}), None)
    assert resp["statusCode"] == 400


def test_unauthenticated_is_401(users_table):
    from handlers.students import handler

    resp = handler(make_event("GET"), None)  # no claims
    assert resp["statusCode"] == 401


def test_list_returns_only_that_coachs_students(users_table):
    from handlers.students import handler

    handler(make_event("POST", "u_coach1", {"name": "Alice"}), None)
    handler(make_event("POST", "u_coach1", {"name": "Bob"}), None)
    handler(make_event("POST", "u_coach2", {"name": "Carol"}), None)

    resp = handler(make_event("GET", "u_coach1"), None)
    assert resp["statusCode"] == 200
    names = sorted(s["name"] for s in json.loads(resp["body"])["students"])
    assert names == ["Alice", "Bob"]  # Carol (coach2) excluded


def test_unsupported_method_405(users_table):
    from handlers.students import handler

    resp = handler(make_event("DELETE", "u_coach1"), None)
    assert resp["statusCode"] == 405
