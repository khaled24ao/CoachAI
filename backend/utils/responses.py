"""Standard JSON response helpers.

Provides consistent response formats for API endpoints.
"""

from typing import Any, Dict, Optional, Union
from flask import jsonify, make_response


def success_response(
    data: Optional[Dict[str, Any]] = None,
    message: str = "Success",
    status_code: int = 200,
) -> tuple:
    """Return a standardized success response.

    Args:
        data: Response data dictionary
        message: Success message
        status_code: HTTP status code

    Returns:
        Tuple of (response_json, status_code)
    """
    payload = {
        "success": True,
        "message": message,
        "data": data or {},
    }
    return jsonify(payload), status_code


def error_response(
    error_type: str,
    message: str,
    details: Optional[Dict[str, Any]] = None,
    status_code: int = 400,
) -> tuple:
    """Return a standardized error response.

    Args:
        error_type: Error category identifier
        message: Human-readable error message
        details: Additional error details
        status_code: HTTP status code

    Returns:
        Tuple of (response_json, status_code)
    """
    payload = {
        "success": False,
        "error": {
            "type": error_type,
            "message": message,
            "details": details or {},
        },
    }
    return jsonify(payload), status_code


def validation_error(
    errors: Union[str, Dict[str, str], list],
    message: str = "Validation failed",
) -> tuple:
    """Return a validation error response.

    Args:
        errors: Validation errors (can be string, dict, or list)
        message: Error message

    Returns:
        Tuple of (response_json, status_code)
    """
    if isinstance(errors, str):
        errors = {"field": errors}
    elif isinstance(errors, list):
        errors = {"errors": errors}

    return error_response(
        error_type="validation_error",
        message=message,
        details=errors,
        status_code=400,
    )


def not_found_error(resource: str = "Resource") -> tuple:
    """Return a not found error response."""
    return error_response(
        error_type="not_found",
        message=f"{resource} not found",
        status_code=404,
    )


def unauthorized_error(message: str = "Authentication required") -> tuple:
    """Return an unauthorized error response."""
    return error_response(
        error_type="unauthorized",
        message=message,
        status_code=401,
    )


def forbidden_error(message: str = "Permission denied") -> tuple:
    """Return a forbidden error response."""
    return error_response(
        error_type="forbidden",
        message=message,
        status_code=403,
    )


def server_error(message: str = "Internal server error") -> tuple:
    """Return a server error response."""
    return error_response(
        error_type="server_error",
        message=message,
        status_code=500,
    )


def paginated_response(
    items: list,
    total: int,
    page: int = 1,
    per_page: int = 20,
    message: str = "Success",
) -> tuple:
    """Return a paginated response.

    Args:
        items: List of items
        total: Total count of items
        page: Current page number
        per_page: Items per page
        message: Success message

    Returns:
        Tuple of (response_json, status_code)
    """
    total_pages = (total + per_page - 1) // per_page if per_page > 0 else 0

    payload = {
        "success": True,
        "message": message,
        "data": {
            "items": items,
            "pagination": {
                "total": total,
                "page": page,
                "per_page": per_page,
                "total_pages": total_pages,
                "has_next": page < total_pages,
                "has_prev": page > 1,
            },
        },
    }
    return jsonify(payload), 200
