from app.services.identity import build_identity_key


def test_build_identity_key_for_user_and_device() -> None:
    assert build_identity_key("u1", "d1") == "user:u1|device:d1"


def test_build_identity_key_for_guest_device() -> None:
    assert build_identity_key(None, "d2") == "guest:d2"
