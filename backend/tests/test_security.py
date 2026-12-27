from app.core.security import create_access_token, decode_access_token, hash_password, verify_password


def test_password_hash_and_token() -> None:
    hashed = hash_password("automate-ai-test-password")
    assert verify_password("automate-ai-test-password", hashed)
    token = create_access_token("42")
    claims = decode_access_token(token)
    assert claims["sub"] == "42"
    assert claims["iss"] == "automate-ai"