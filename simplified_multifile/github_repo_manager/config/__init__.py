"""Configuration management for GitHub Repository Manager."""
import argparse
import os
from dataclasses import dataclass, field
from typing import Optional, List


def parse_arguments():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="GitHub Repository Manager - Python 3.14 t-string Demo",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                              # Run with minimal output
  %(prog)s -v                           # Run with info logging
  %(prog)s -vv                          # Run with debug logging + verbose details
  %(prog)s --username octocat -v        # Info mode with custom username
  %(prog)s --search-term python -vv     # Debug mode search for 'python'
        """
    )

    # Use action='count' to support -v and -vv
    parser.add_argument(
        '-v', '--verbose',
        action='count',
        default=0,
        help='Increase verbosity: -v for info, -vv for debug + extra details'
    )

    parser.add_argument(
        '--username',
        default='octocat',
        help='GitHub username to fetch repositories from (default: octocat)'
    )

    parser.add_argument(
        '--search-term',
        default='hello',
        help='Search term to filter repositories (default: hello)'
    )

    parser.add_argument(
        '--db-file',
        help='Database file path (default: repos.db)'
    )

    parser.add_argument(
        '--github-token',
        help='GitHub API token (can also use GITHUB_TOKEN env var)'
    )

    parser.add_argument(
        '--timeout',
        type=int,
        default=10,
        help='Request timeout in seconds (default: 10)'
    )

    return parser.parse_args()


@dataclass
class Config:
    db_file: str = "repos.db"
    github_token: Optional[str] = None
    per_page: int = 10
    timeout: int = 10
    cache_duration: int = 3600
    verbose: int = 0
    version_strategies: List[str] = field(default_factory=lambda: ['git', 'api'])

    @classmethod
    def from_env(cls, args=None):
        """Create config from environment and command line args."""
        return cls(
            db_file=args.db_file if args and args.db_file else os.getenv('DB_FILE', 'repos.db'),
            github_token=args.github_token if args and args.github_token else os.getenv('GITHUB_TOKEN'),
            cache_duration=int(os.getenv('CACHE_DURATION', '3600')),
            timeout=args.timeout if args else 10,
            verbose=args.verbose if args else 0,
        )