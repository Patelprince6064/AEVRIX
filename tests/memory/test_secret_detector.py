"""Tests for SecretDetector and security policies."""
from agent.memory.security import SecretDetector


def test_secret_detection_allowed():
    clean_text = "The NOVA agent platform is built with FastAPI and React."
    res = SecretDetector.check_memory_candidate(clean_text)
    assert res.allowed is True
    assert SecretDetector.is_sensitive(clean_text) is False


def test_secret_detection_api_keys():
    samples = [
        "My API key is sk-1234567890abcdef1234567890abcdef",
        "Google key is AIzaSyD98765432101234567890123456789012",
        "Authorization: Bearer abcdef1234567890abcdef1234567890",
        "github_token = 'ghp_1234567890abcdef1234567890abcdef1234'",
    ]
    for s in samples:
        res = SecretDetector.check_memory_candidate(s)
        assert res.allowed is False, f"Should have blocked secret: {s}"
        assert SecretDetector.is_sensitive(s) is True


def test_secret_detection_private_keys_and_db_urls():
    pk = "-----BEGIN RSA PRIVATE KEY-----\nMIIEowIBAAKCAQEA0...\n-----END RSA PRIVATE KEY-----"
    res = SecretDetector.check_memory_candidate(pk)
    assert res.allowed is False

    db_url = "Connecting to postgres://admin:supersecret123@db.internal:5432/mydb"
    res_db = SecretDetector.check_memory_candidate(db_url)
    assert res_db.allowed is False


def test_pii_detection():
    ssn_text = "User SSN is 123-45-6789"
    res = SecretDetector.check_memory_candidate(ssn_text)
    assert res.allowed is False
    assert SecretDetector.is_pii(ssn_text) is True
