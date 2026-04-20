"""Input validation helpers.

Provides validation functions for user input data.
"""

import re
from typing import Dict, List, Optional, Union, Any


def validate_required(
    data: Dict[str, Any],
    required_fields: List[str],
) -> List[str]:
    """Validate that required fields are present and not empty.

    Args:
        data: Dictionary of input data
        required_fields: List of required field names

    Returns:
        List of error messages (empty if all valid)
    """
    errors = []
    for field in required_fields:
        if field not in data:
            errors.append(f"'{field}' is required")
        elif data[field] is None or (isinstance(data[field], str) and not data[field].strip()):
            errors.append(f"'{field}' cannot be empty")
    return errors


def validate_email(email: str) -> bool:
    """Validate email format.

    Args:
        email: Email address to validate

    Returns:
        True if valid, False otherwise
    """
    if not email:
        return False
    email_regex = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(email_regex, email) is not None


def validate_password(
    password: str,
    min_length: int = 8,
    require_upper: bool = True,
    require_lower: bool = True,
    require_digit: bool = True,
    require_special: bool = False,
) -> List[str]:
    """Validate password strength.

    Args:
        password: Password to validate
        min_length: Minimum length requirement
        require_upper: Require uppercase letter
        require_lower: Require lowercase letter
        require_digit: Require digit
        require_special: Require special character

    Returns:
        List of validation errors (empty if valid)
    """
    errors = []

    if len(password) < min_length:
        errors.append(f"Password must be at least {min_length} characters long")

    if require_upper and not any(c.isupper() for c in password):
        errors.append("Password must contain at least one uppercase letter")

    if require_lower and not any(c.islower() for c in password):
        errors.append("Password must contain at least one lowercase letter")

    if require_digit and not any(c.isdigit() for c in password):
        errors.append("Password must contain at least one digit")

    if require_special and not any(not c.isalnum() for c in password):
        errors.append("Password must contain at least one special character")

    return errors


def validate_range(
    value: Union[int, float],
    min_val: Union[int, float],
    max_val: Union[int, float],
    field_name: str = "value",
) -> List[str]:
    """Validate that a value is within a range.

    Args:
        value: Value to validate
        min_val: Minimum allowed value
        max_val: Maximum allowed value
        field_name: Name of the field for error messages

    Returns:
        List of error messages (empty if valid)
    """
    errors = []
    if value < min_val:
        errors.append(f"{field_name} must be at least {min_val}")
    if value > max_val:
        errors.append(f"{field_name} must be at most {max_val}")
    return errors


def validate_date_string(date_str: str, format: str = "%Y-%m-%d") -> tuple[bool, Optional[str]]:
    """Validate date string format.

    Args:
        date_str: Date string to validate
        format: Expected date format

    Returns:
        Tuple of (is_valid, error_message)
    """
    from datetime import datetime

    try:
        datetime.strptime(date_str, format)
        return True, None
    except ValueError:
        return False, f"Date must be in format {format}"


def validate_enum(
    value: Any,
    allowed_values: List[Any],
    field_name: str = "value",
) -> Optional[str]:
    """Validate that value is one of allowed values.

    Args:
        value: Value to validate
        allowed_values: List of allowed values
        field_name: Name of the field for error message

    Returns:
        Error message or None if valid
    """
    if value not in allowed_values:
        return f"{field_name} must be one of {allowed_values}"
    return None


def sanitize_string(value: str, max_length: Optional[int] = None) -> str:
    """Sanitize a string input.

    Args:
        value: Input string
        max_length: Optional maximum length

    Returns:
        Sanitized string
    """
    # Strip whitespace
    sanitized = value.strip()

    if max_length and len(sanitized) > max_length:
        sanitized = sanitized[:max_length]

    return sanitized


def validate_username(username: str) -> List[str]:
    """Validate username format.

    Args:
        username: Username to validate

    Returns:
        List of validation errors
    """
    errors = []

    if not username:
        errors.append("Username is required")
        return errors

    username = username.strip()

    if len(username) < 3:
        errors.append("Username must be at least 3 characters")

    if len(username) > 80:
        errors.append("Username must be at most 80 characters")

    # Allow alphanumeric, underscore, hyphen
    if not re.match(r'^[a-zA-Z0-9_-]+$', username):
        errors.append("Username can only contain letters, numbers, underscores, and hyphens")

    return errors
