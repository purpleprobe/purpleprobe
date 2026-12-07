"""Input validation utilities for security-sensitive operations.

Provides validators for user inputs that are used in command construction or other
security-sensitive contexts to prevent injection attacks and ensure data integrity.
"""
import re
from urllib.parse import urlparse
import validators


def validate_target(target: str) -> str:
    """
    Validate a security scan target (URL, domain, or IP address).

    HIGH-03 fix: Prevents command injection by validating target format.

    Args:
        target: User-supplied target string

    Returns:
        Sanitized target string

    Raises:
        ValueError: If target contains invalid characters or format
    """
    if not target or len(target) > 500:
        raise ValueError("Target must be between 1 and 500 characters")

    # Check for shell metacharacters that could enable command injection
    dangerous_chars = [';', '|', '&', '$', '`', '\n', '\r', '\0', '>', '<', '(', ')', '{', '}']
    for char in dangerous_chars:
        if char in target:
            raise ValueError(f"Target contains invalid character: {char}")

    # Trim whitespace
    target = target.strip()

    # Check if it's a valid URL
    if target.startswith(('http://', 'https://')):
        parsed = urlparse(target)
        if not parsed.netloc:
            raise ValueError("Invalid URL format")
        # Validate the domain part
        if not validators.domain(parsed.netloc.split(':')[0]):
            # Try as IP
            ip_part = parsed.netloc.split(':')[0]
            if not (validators.ipv4(ip_part) or validators.ipv6(ip_part)):
                raise ValueError("URL contains invalid domain or IP address")
        return target

    # Check if it's a valid domain
    if validators.domain(target):
        return target

    # Check if it's a valid IP address (v4 or v6)
    if validators.ipv4(target) or validators.ipv6(target):
        return target

    # Check if it's a domain with port (e.g., example.com:8080)
    if ':' in target:
        host, port = target.rsplit(':', 1)
        if port.isdigit() and 1 <= int(port) <= 65535:
            if validators.domain(host) or validators.ipv4(host) or validators.ipv6(host):
                return target

    raise ValueError(
        "Target must be a valid URL, domain name, or IP address. "
        "Examples: https://example.com, example.com, 192.168.1.1"
    )


def sanitize_goal(goal: str) -> str:
    """
    Sanitize a task goal string.

    Args:
        goal: User-supplied goal description

    Returns:
        Sanitized goal string

    Raises:
        ValueError: If goal is invalid
    """
    if not goal or len(goal) > 10000:
        raise ValueError("Goal must be between 1 and 10000 characters")

    # Check for null bytes
    if '\0' in goal:
        raise ValueError("Goal contains invalid null byte")

    return goal.strip()


def validate_regex_pattern(pattern: str) -> str:
    """
    Validate a regex pattern to prevent ReDoS attacks.

    HIGH-04 fix: Validates regex patterns before compilation.

    Args:
        pattern: Regex pattern string

    Returns:
        Validated pattern

    Raises:
        ValueError: If pattern is too complex or invalid
    """
    if not pattern or len(pattern) > 500:
        raise ValueError("Pattern must be between 1 and 500 characters")

    # Check for excessive backtracking patterns (simple heuristic)
    # Patterns like (a+)+ or (a*)*  can cause ReDoS
    redos_patterns = [
        r'\([^\)]*\+\)\+',  # (x+)+
        r'\([^\)]*\*\)\*',  # (x*)*
        r'\([^\)]*\+\)\*',  # (x+)*
        r'\([^\)]*\*\)\+',  # (x*)+
    ]

    for redos_pattern in redos_patterns:
        if re.search(redos_pattern, pattern):
            raise ValueError(
                "Pattern contains potentially dangerous nested quantifiers that could cause ReDoS. "
                "Please simplify your regex pattern."
            )

    # Try to compile to check validity
    try:
        re.compile(pattern)
    except re.error as e:
        raise ValueError(f"Invalid regex pattern: {e}")

    return pattern


def validate_command_safe_string(value: str, field_name: str = "field") -> str:
    """
    Validate that a string is safe for use in command construction.

    Args:
        value: String to validate
        field_name: Name of the field (for error messages)

    Returns:
        Validated string

    Raises:
        ValueError: If string contains dangerous characters
    """
    if not value:
        raise ValueError(f"{field_name} cannot be empty")

    # Check for shell metacharacters
    dangerous_chars = [';', '|', '&', '$', '`', '\n', '\r', '\0', '>', '<']
    for char in dangerous_chars:
        if char in value:
            raise ValueError(f"{field_name} contains invalid character: {char}")

    return value
