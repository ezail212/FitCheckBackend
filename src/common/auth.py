"""Extract the caller's identity from the API Gateway + Cognito authorizer.

API Gateway validates the JWT before the Lambda runs and places the token's
verified claims on the event. The `sub` claim is the Cognito user id, which we
use as the coach's `userId` throughout FitCheck.
"""


def coach_id_from_event(event: dict) -> str | None:
    claims = (
        event.get("requestContext", {})
        .get("authorizer", {})
        .get("claims", {})
    )
    return claims.get("sub")