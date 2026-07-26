import pytest


@pytest.fixture(autouse=True)
def aws_credentials(monkeypatch):
    """Dummy creds so botocore uses the env provider under moto and never
    reaches the real (SSO/login) credential chain on this machine."""
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
    monkeypatch.setenv("AWS_SESSION_TOKEN", "testing")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-west-2")
