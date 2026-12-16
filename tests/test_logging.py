from app.logging_config import mask_sensitive


def test_masks_sensitive_keys():
    event = {
        "email": "person@example.com",
        "phone": "+380501234567",
        "status": "accepted",
    }

    result = mask_sensitive(None, None, event)

    assert result["email"] == "***REDACTED***"
    assert result["phone"] == "***REDACTED***"
    assert result["status"] == "accepted"


def test_masks_nested_sensitive_fields():
    event = {
        "record": {
            "email": "person@example.com",
            "metadata": {
                "token": "secret-token",
            },
        }
    }

    result = mask_sensitive(None, None, event)

    assert result["record"]["email"] == "***REDACTED***"
    assert result["record"]["metadata"]["token"] == "***REDACTED***"


def test_masks_email_inside_text():
    event = {"message": "Contact person@example.com"}

    result = mask_sensitive(None, None, event)

    assert "person@example.com" not in result["message"]
