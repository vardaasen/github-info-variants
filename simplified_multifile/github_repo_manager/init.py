"""
GitHub Repository Manager - Python 3.14 t-string Demo

A demonstration of Python 3.14's t-string template literals (PEP 750) for safer
string interpolation in database operations and structured logging.
"""

__version__ = "2.0.0"
__author__ = "GitHub Repository Manager"
__description__ = "Python 3.14 t-string demonstration with GitHub API integration"

from .main import GitHubRepoManager, main
from .config import Config, parse_arguments
from .models import GitHubAPIError, TemplateMessage
from .logging import Logger, log_context
from .database import DatabaseManager
from .github import GitHubClient, PythonVersionChecker

__all__ = [
    'GitHubRepoManager',
    'Config',
    'Logger',
    'DatabaseManager',
    'GitHubClient',
    'PythonVersionChecker',
    'GitHubAPIError',
    'TemplateMessage',
    'main',
    'parse_arguments',
    'log_context'
]