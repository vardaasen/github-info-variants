#!/usr/bin/env python3
"""
Simple GitHub Repository Manager - Python 3.14 t-string Demo.

This application demonstrates the new t-string template literals introduced in Python 3.14 (PEP 750).
It fetches GitHub repositories, stores them in a SQLite database, and performs searches with
structured logging using t-strings.
"""
import sys
import os
from typing import Optional

from .config import parse_arguments, Config
from .logging import Logger
from .database import DatabaseManager
from .github import GitHubClient, PythonVersionChecker
from .models import GitHubAPIError


def check_python_versions(verbose_level: int = 0) -> None:
    """Check Python versions using PythonVersionChecker."""
    logger = Logger(__name__, verbose_level)
    github_token = os.getenv('GITHUB_TOKEN')
    checker = PythonVersionChecker(logger, github_token)
    checker.check_and_display_versions()


class GitHubRepoManager:
    def __init__(self, config: Optional[Config] = None):
        self.config = config or Config.from_env()
        self.logger = Logger(__name__, verbose_level=self.config.verbose)
        self.db_manager = DatabaseManager(self.config.db_file, self.logger)
        self.github_client = GitHubClient(self.config, self.logger)

    def run(self, username: str, search_term: str = "python"):
        self.logger.info_t(t"Starting GitHub Repository Manager")
        self.logger.verbose_t(t"Manager configuration | db_file={self.config.db_file}, verbose={self.config.verbose}")

        try:
            # Setup database
            self.logger.verbose_t(t"Setting up database")
            self.db_manager.setup_database()

            # Fetch repositories
            self.logger.info_t(t"Fetching repositories | username={username}")
            self.logger.verbose_t(
                t"Fetch configuration | per_page={self.config.per_page}, timeout={self.config.timeout}")

            repos = self.github_client.fetch_repositories(username, limit=10)

            if not repos:
                self.logger.error_t(t"No repositories found | username={username}")
                return

            self.logger.verbose_t(t"Repository fetch successful | count={len(repos)}")

            # Store in database
            self.db_manager.store_repositories(repos)

            # Perform search
            self.logger.info_t(t"Searching repositories | search_term={search_term}")
            results = self.db_manager.search_repositories(search_term)

            # Display results
            self._display_results(results, search_term)

            self.logger.info_t(t"GitHub Repository Manager completed successfully")
            self.logger.verbose_t(t"Final stats | repos_fetched={len(repos)}, search_results={len(results)}")

        except Exception as e:
            error_msg = str(e)
            self.logger.error_t(t"Application error | error={error_msg}")
            self.logger.verbose_t(t"Exception details | type={type(e).__name__}, args={e.args}")
            raise

    def _display_results(self, results: list, search_term: str):
        if results:
            count = len(results)
            print(f"\nFound {count} repositories matching '{search_term}':")
            for name, url, description in results:
                desc = (description[:40] + "...") if description and len(description) > 40 else (description or "No description")
                print(f"• {name}: {desc}")
                print(f"  URL: {url}\n")
        else:
            print(f"No repositories found matching '{search_term}'")

    def demonstrate_security_benefits(self):
        """Demonstrate t-string security benefits with verbose details."""
        print("\n  T-string Security Demonstration:")
        print("=" * 50)

        # SQL Injection Prevention
        malicious_input = "'; DROP TABLE repositories;--"
        template = t"SELECT * FROM repositories WHERE name = {malicious_input}"

        self.logger.verbose_t(t"Demonstrating SQL injection prevention")
        self.logger.verbose_t(t"Malicious input created | input={malicious_input}")

        query, params = self.db_manager._sanitize_sql_template(template)

        print(f"Malicious input: {malicious_input}")
        print(f"Safe SQL query: {query}")
        print(f"Parameters: {params}")

        if self.config.verbose:
            print(f"\n  VERBOSE: Template processing details:")
            print(f"   - Original template: SELECT * FROM repositories WHERE name = {{malicious_input}}")
            print(f"   - Sanitized query: {query}")
            print(f"   - Parameter count: {len(params)}")
            print(f"   - Parameter types: {[type(p).__name__ for p in params]}")
            print(f"   - SQL injection prevented: OK")

        print("\n  T-strings prevent SQL injection by separating template structure from data!")

        self.logger.verbose_t(t"Security demonstration completed successfully")


def main():
    """Entry point for the application."""
    args = parse_arguments()

    print("  GitHub Repository Manager - Python 3.14 t-string Demo")
    print("=" * 60)

    # Show mode info based on verbosity level
    if args.verbose >= 2:
        print("   DEBUG MODE ENABLED (maximum verbosity)")
        print(f"  Arguments: username={args.username}, search_term={args.search_term}")
        print("-" * 40)
    elif args.verbose >= 1:
        print("  INFO MODE ENABLED")
        print(f"  Running: --username {args.username} --search-term {args.search_term}")
        print("-" * 40)

    check_python_versions(args.verbose)

    # Create config and run application
    config = Config.from_env(args)
    manager = GitHubRepoManager(config)

    try:
        manager.run(args.username, args.search_term)

        # Show security demonstration if verbose
        if args.verbose >= 1:
            manager.demonstrate_security_benefits()

    except GitHubAPIError as e:
        print(f"GitHub API Error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Application Error: {e}")
        if args.verbose >= 2:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()