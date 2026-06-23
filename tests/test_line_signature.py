from loinc_query.line import signature

SECRET = "test-channel-secret"
BODY = b'{"events":[]}'


def test_verify_accepts_valid_signature():
    sig = signature.sign(SECRET, BODY)
    assert signature.verify(SECRET, BODY, sig) is True


def test_verify_rejects_tampered_body():
    sig = signature.sign(SECRET, BODY)
    assert signature.verify(SECRET, b'{"events":[1]}', sig) is False


def test_verify_rejects_wrong_secret():
    sig = signature.sign("other-secret", BODY)
    assert signature.verify(SECRET, BODY, sig) is False


def test_verify_rejects_missing_header():
    assert signature.verify(SECRET, BODY, None) is False
