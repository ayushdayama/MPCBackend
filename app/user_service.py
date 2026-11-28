import base64
import hashlib
import hmac
import logging
import re
import secrets
from firebase_admin import firestore
from typing import Optional, Dict
import sys

db = firestore.client()
_PASSWORD_HASH_SCHEME = "pbkdf2_sha256"
_PASSWORD_HASH_ITERATIONS = 600_000
_MIN_PASSWORD_HASH_ITERATIONS = 100_000
_MAX_PASSWORD_HASH_ITERATIONS = 1_000_000
_PASSWORD_SALT_BYTES = 16


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(_PASSWORD_SALT_BYTES)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        _PASSWORD_HASH_ITERATIONS,
    )
    encoded_salt = base64.urlsafe_b64encode(salt).decode("ascii").rstrip("=")
    encoded_digest = base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")
    return f"{_PASSWORD_HASH_SCHEME}${_PASSWORD_HASH_ITERATIONS}${encoded_salt}${encoded_digest}"


def verify_password(password: str, stored_hash: object) -> tuple[bool, bool]:
    """Return whether the secret matches and whether its hash needs upgrading."""
    if not isinstance(stored_hash, str):
        return False, False

    if stored_hash.startswith(f"{_PASSWORD_HASH_SCHEME}$"):
        try:
            scheme, iterations_value, salt_value, digest_value = stored_hash.split("$")
            iterations = int(iterations_value)
            if not _MIN_PASSWORD_HASH_ITERATIONS <= iterations <= _MAX_PASSWORD_HASH_ITERATIONS:
                return False, False
            salt = _decode_hash_component(salt_value)
            expected_digest = _decode_hash_component(digest_value)
            if len(salt) != _PASSWORD_SALT_BYTES or len(expected_digest) != 32:
                return False, False
        except (ValueError, TypeError):
            return False, False

        actual_digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt, iterations
        )
        return hmac.compare_digest(actual_digest, expected_digest), iterations < _PASSWORD_HASH_ITERATIONS

    if re.fullmatch(r"[0-9a-fA-F]{64}", stored_hash):
        legacy_digest = hashlib.sha256(password.encode("utf-8")).hexdigest()
        return hmac.compare_digest(legacy_digest, stored_hash.lower()), True

    return False, False


def _decode_hash_component(value: str) -> bytes:
    padded_value = value + "=" * (-len(value) % 4)
    return base64.b64decode(padded_value, altchars=b"-_", validate=True)


def _normalize_security_answer(answer: str) -> str:
    return answer.strip().casefold()


def create_user(username: str, password: str) -> Dict:
    """
    Create a new user in the cycle-sense-users collection
    Returns: Dict with success status and message/error
    """
    try:
        # Check if username already exists
        users_ref = db.collection("cycle-sense-users")
        username_key = username.casefold()
        if any(
            (doc.to_dict() or {}).get("username", "").casefold() == username_key
            for doc in users_ref.stream()
        ):
            return {"success": False, "error": "Username already exists"}

        # Hash the password
        hashed_password = hash_password(password)

        # Accept security question and answer from global context (set by FastAPI endpoint)
        # Use global context for security question/answer if available
        security_question = None
        security_answer = None
        # Try both app.main and __main__ for context
        main_mod = sys.modules.get('app.main')
        if not main_mod:
            main_mod = sys.modules.get('__main__')
        if main_mod and hasattr(main_mod, '_SECURITY_CONTEXT') and main_mod._SECURITY_CONTEXT:
            security_question = main_mod._SECURITY_CONTEXT.get('security_question')
            security_answer = main_mod._SECURITY_CONTEXT.get('security_answer')
        normalized_security_answer = (
            _normalize_security_answer(security_answer)
            if isinstance(security_answer, str) and security_answer.strip()
            else None
        )
        user_data = {
            "username": username,
            "password": hashed_password,
            "securityQuestion": security_question,
            "securityAnswer": (
                hash_password(normalized_security_answer)
                if normalized_security_answer
                else None
            ),
        }

        users_ref.document(username).set(user_data)

        # Initialize user's menstrual data document in 'menstrual_data' collection
        db.collection("menstrual_data").document(username).set({})

        return {"success": True, "message": "User created successfully"}
    except Exception:
        logging.exception("Account creation failed")
        return {"success": False, "error": "Unable to create account right now. Please try again."}


def get_security_question(username: str) -> Dict:
    """Get the security question for a given username."""
    try:
        user_doc = db.collection("cycle-sense-users").document(username).get()
        if not user_doc.exists:
            return {"success": False, "error": "User not found"}
        user_data = user_doc.to_dict() or {}
        return {"success": True, "securityQuestion": user_data.get("securityQuestion")}
    except Exception:
        logging.exception("Account recovery question lookup failed")
        return {"success": False, "error": "Unable to retrieve account recovery details. Please try again."}


def verify_security_answer_and_reset(username: str, security_answer: str, new_password: str) -> Dict:
    """Verify the security answer and reset the password if correct."""
    try:
        user_ref = db.collection("cycle-sense-users").document(username)
        user_doc = user_ref.get()
        if not user_doc.exists:
            return {"success": False, "error": "User not found"}
        user_data = user_doc.to_dict() or {}
        stored_answer = user_data.get("securityAnswer")
        normalized_answer = _normalize_security_answer(security_answer)
        if not isinstance(stored_answer, str):
            return {"success": False, "error": "Incorrect security answer"}

        if stored_answer.startswith(f"{_PASSWORD_HASH_SCHEME}$"):
            answer_matches, _ = verify_password(normalized_answer, stored_answer)
            upgrade_security_answer = False
        else:
            answer_matches = hmac.compare_digest(
                stored_answer.strip().casefold(), normalized_answer
            )
            upgrade_security_answer = answer_matches
        if not answer_matches:
            return {"success": False, "error": "Incorrect security answer"}

        # Reset password
        updates = {"password": hash_password(new_password)}
        if upgrade_security_answer:
            updates["securityAnswer"] = hash_password(normalized_answer)
        user_ref.update(updates)
        return {"success": True, "message": "Password reset successfully"}
    except Exception:
        logging.exception("Password recovery failed")
        return {"success": False, "error": "Unable to reset the password right now. Please try again."}


def validate_login(username: str, password: str) -> Dict:
    """
    Validate user login credentials
    Returns: Dict with validation result and user's collection name if successful
    """
    try:
        users_ref = db.collection("cycle-sense-users")
        users = users_ref.stream()

        username_key = username.casefold()

        for user_doc in users:
            user_data = user_doc.to_dict() or {}
            stored_username = user_data.get("username") or user_doc.id
            if (
                isinstance(stored_username, str)
                and stored_username.casefold() == username_key
            ):
                password_matches, upgrade_hash = verify_password(
                    password, user_data.get("password")
                )
                if not password_matches:
                    continue
                if upgrade_hash:
                    try:
                        users_ref.document(user_doc.id).update(
                            {"password": hash_password(password)}
                        )
                    except Exception:
                        logging.exception("Legacy password hash upgrade failed")
                return {
                    "success": True,
                    "username": stored_username,
                }

        return {"success": False, "error": "Invalid credentials"}
    except Exception:
        logging.exception("Login validation failed")
        return {"success": False, "error": "Unable to sign in right now. Please try again."}


def get_user_collection(username: str) -> Optional[str]:
    """Get the collection name for a given username"""
    # This function is no longer needed with the new structure, but kept for compatibility
    # Returns the username as the document ID for user's data
    return username
