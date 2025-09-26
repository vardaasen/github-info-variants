"""Data models and exceptions for GitHub Repository Manager."""
import sys

# Version check first thing
if sys.version_info < (3, 14):
    print(f"   This application requires Python 3.14+")
    print(f"   Current version: {sys.version}")
    print(f"   Please upgrade to Python 3.14 to use t-string template literals (PEP 750)")
    sys.exit(1)

# Now we can safely import Python 3.14+ features
from string.templatelib import Template, Interpolation
from typing import Optional, List, Dict, Any


class GitHubAPIError(Exception):
    """Base exception for GitHub API errors."""
    pass


class TemplateMessage:
    """Wrapper for t-string templates to enable structured logging."""

    def __init__(self, template: Template):
        if not isinstance(template, Template):
            raise TypeError("t-string template expected")
        self.template = template

    @property
    def message(self) -> str:
        """Convert template to plain string message."""
        parts = []
        for item in self.template:
            if isinstance(item, str):
                parts.append(item)
            else:
                # Apply conversion and formatting
                value = item.value
                if item.conversion:
                    conversion_funcs = {"a": ascii, "r": repr, "s": str}
                    if item.conversion in conversion_funcs:
                        value = conversion_funcs[item.conversion](value)

                if item.format_spec:
                    value = format(value, item.format_spec)

                parts.append(str(value))
        return "".join(parts)

    @property
    def context_dict(self) -> Dict[str, Any]:
        """Extract interpolation values as structured context."""
        context = {}
        for item in self.template:
            if isinstance(item, Interpolation):
                # Use expression as key, value as data
                key = item.expression.replace(" ", "_").replace(".", "_")
                context[key] = item.value
        return context

    def __str__(self):
        return self.message