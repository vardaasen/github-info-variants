"""Simple GitHub Repository Manager - Python 3.14 t-string Demo."""
import sqlite3
import urllib.request
import urllib.error
import json
import logging
import os
import argparse
import sys
import re
from contextlib import contextmanager
import subprocess
import time
from dataclasses import dataclass, field
from typing import Optional, List, Tuple, Dict, Any, Union

# Version check first thing
if sys.version_info < (3, 14):
    print(f"   This application requires Python 3.14+")
    print(f"   Current version: {sys.version}")
    print(f"   Please upgrade to Python 3.14 to use t-string template literals (PEP 750)")
    sys.exit(1)

# Now we can safely import Python 3.14+ features
from string.templatelib import Template, Interpolation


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


class PythonVersionChecker:
    def __init__(self, logger: 'Logger', github_token: Optional[str] = None):
        self.logger = logger
        self.github_token = github_token
        self.cache = {}
        self.cache_duration = 3600

    def is_cache_valid(self, key: str) -> bool:
        """Check if cached data is still valid."""
        if key not in self.cache:
            return False

        cached_time, _ = self.cache[key]
        return (time.time() - cached_time) < self.cache_duration

    def get_cached_or_fetch(self, key: str, fetch_func) -> Optional[Tuple[str, str]]:
        """Get from cache or fetch new data."""
        if self.is_cache_valid(key):
            _, data = self.cache[key]
            cache_age = int(time.time() - self.cache[key][0])
            self.logger.verbose_t(t"Using cached Python versions | age_seconds={cache_age}")
            return data

        data = fetch_func()
        if data and data[0]:  # If we got valid data
            self.cache[key] = (time.time(), data)

        return data

    def fetch_with_git_strategy(self) -> Optional[Tuple[str, str]]:
        """Use git ls-remote strategy for better reliability."""
        try:
            self.logger.verbose_t(t"Starting git ls-remote strategy")
            self.logger.info_t(t"Trying git ls-remote strategy for Python versions")

            cmd = [
                'git', 'ls-remote', '--tags', '--sort=v:refname',
                'https://github.com/python/cpython',
                'refs/tags/v*'
            ]

            # Verbose: Show the exact command
            cmd_str = ' '.join(cmd)
            self.logger.verbose_t(t"Executing git command | command={cmd_str}")

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30,
                env={'GIT_TERMINAL_PROMPT': '0'}
            )

            # Verbose: Show result details
            self.logger.verbose_t(
                t"Git command completed | return_code={result.returncode}, stdout_lines={len(result.stdout.splitlines()) if result.stdout else 0}")

            if result.returncode == 0:
                lines = result.stdout.strip().split('\n')
                stable_versions = []
                all_versions = []

                self.logger.verbose_t(t"Processing git output | total_lines={len(lines)}")

                for line in lines:
                    if 'refs/tags/v' in line:
                        version = line.split('refs/tags/v')[1]
                        version = re.sub(r'\^{}$', '', version)

                        all_versions.append(version)

                        # Check if it's a stable version (no a, b, rc)
                        if not re.search(r'[abc]\d*|rc\d*', version):
                            stable_versions.append(version)
                            self.logger.verbose_t(t"Found stable version | version={version}")
                        else:
                            self.logger.verbose_t(t"Found pre-release version | version={version}")

                latest_stable = stable_versions[-1] if stable_versions else None
                latest_any = all_versions[-1] if all_versions else None

                self.logger.verbose_t(
                    t"Git parsing complete | stable_count={len(stable_versions)}, total_count={len(all_versions)}")

                if latest_stable:
                    self.logger.info_t(t"Git strategy successful | stable={latest_stable}, latest={latest_any}")
                    return latest_stable, latest_any

        except (subprocess.TimeoutExpired, subprocess.CalledProcessError, FileNotFoundError) as e:
            error_msg = str(e)
            self.logger.error_t(t"Git strategy failed | error={error_msg}")
            self.logger.verbose_t(t"Git strategy exception details | type={type(e).__name__}, message={error_msg}")

        return None, None

    def fetch_with_github_api(self) -> Optional[Tuple[str, str]]:
        """Enhanced GitHub API strategy with better error handling."""
        url = "https://api.github.com/repos/python/cpython/releases"

        try:
            self.logger.verbose_t(t"Starting GitHub API strategy")
            self.logger.info_t(t"Trying GitHub API strategy | url={url}")

            headers = {
                'User-Agent': 'SimpleGitHubManager/2.0',
                'Accept': 'application/vnd.github.v3+json'
            }

            if self.github_token:
                headers['Authorization'] = f'Bearer {self.github_token}'
                self.logger.verbose_t(t"Using GitHub token authentication | token_prefix={self.github_token[:8]}...")
            else:
                self.logger.verbose_t(t"No GitHub token - using unauthenticated requests")

            # Verbose: Show request details
            self.logger.verbose_t(t"Making API request | headers_count={len(headers)}")

            request = urllib.request.Request(url, headers=headers)

            with urllib.request.urlopen(request, timeout=15) as response:
                response_size = len(response.read())
                response.seek(0)  # Reset for actual reading

                self.logger.verbose_t(t"API response received | status={response.status}, size_bytes={response_size}")

                if response.status == 200:
                    releases = json.loads(response.read().decode('utf-8'))

                    self.logger.verbose_t(t"JSON parsed successfully | releases_count={len(releases)}")

                    latest_stable = None
                    latest_any = None
                    processed_count = 0

                    for release in releases:
                        processed_count += 1
                        version_match = re.search(r'v(\d+\.\d+\.\d+.*)', release['tag_name'])
                        if version_match:
                            version = version_match.group(1)
                            is_prerelease = release['prerelease']

                            self.logger.verbose_t(t"Processing release | version={version}, prerelease={is_prerelease}")

                            if not latest_any:
                                latest_any = version

                            if not is_prerelease and not latest_stable:
                                latest_stable = version

                    self.logger.verbose_t(t"API processing complete | processed={processed_count}")

                    if latest_stable:
                        self.logger.info_t(t"GitHub API successful | stable={latest_stable}, latest={latest_any}")
                        return latest_stable, latest_any
                else:
                    status_code = response.status
                    self.logger.error_t(t"GitHub API returned error status | status={status_code}")

        except urllib.error.HTTPError as e:
            if e.code == 403:
                self.logger.error_t(t"GitHub API rate limited | code={e.code}")
                self.logger.verbose_t(
                    t"Rate limit details | headers={dict(e.headers) if hasattr(e, 'headers') else 'N/A'}")
            else:
                error_code = e.code
                self.logger.error_t(t"GitHub API HTTP error | code={error_code}")
        except Exception as e:
            error_msg = str(e)
            self.logger.error_t(t"GitHub API error | error={error_msg}")
            self.logger.verbose_t(t"API exception details | type={type(e).__name__}")

        return None, None

    # ADD THIS NEW METHOD TO YOUR EXISTING CLASS:
    def check_and_display_versions(self) -> None:
        """Complete version checking workflow with display."""
        print("  Checking Python versions...")

        current_version = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
        print(f"  Current Python version: {current_version}")
        self.logger.info_t(t"Checking Python versions | current={current_version}")

        # Only show token message in verbose modes
        if self.logger.verbose_level > 0:
            if not self.github_token:
                print("  Consider setting GITHUB_TOKEN to avoid rate limits")
                self.logger.info_t(t"No GitHub token found - may hit rate limits")

        # Fallback versions (update these periodically)
        FALLBACK_VERSIONS = {
            'stable': '3.13.7',
            'latest': '3.14.0rc3'
        }

        # Try multiple strategies in order of preference
        strategies = [
            ("git", self.fetch_with_git_strategy),
            ("api", self.fetch_with_github_api)
        ]

        latest_stable = None
        latest_any = None

        for strategy_name, strategy_func in strategies:
            print(f"... Trying {strategy_name} strategy...")

            try:
                result = self.get_cached_or_fetch(f"python_versions_{strategy_name}", strategy_func)

                if result and result[0]:
                    latest_stable, latest_any = result
                    strategy_used = strategy_name
                    self.logger.info_t(
                        t"Version check successful | strategy={strategy_used}, stable={latest_stable}, latest={latest_any}")
                    break

            except Exception as e:
                error_msg = str(e)
                self.logger.error_t(t"Strategy failed | strategy={strategy_name}, error={error_msg}")
                print(f"  {strategy_name} strategy failed: {e}")
                continue
        else:
            # All strategies failed - use fallback
            self.logger.error_t(t"All version check strategies failed, using fallback")
            print("  All version check strategies failed")
            latest_stable = FALLBACK_VERSIONS['stable']
            latest_any = FALLBACK_VERSIONS['latest']

        # Display results
        self._display_version_results(latest_stable, latest_any, FALLBACK_VERSIONS)
        self._display_tstring_info()
        print("-" * 60)

    def _display_version_results(self, latest_stable: Optional[str], latest_any: Optional[str],
                               fallback_versions: Dict[str, str]) -> None:
        """Display version check results."""
        if latest_stable:
            stable_label = f"{latest_stable}" + (" (fallback)" if latest_stable == fallback_versions['stable'] else "")
            latest_label = f"{latest_any}" + (" (fallback)" if latest_any == fallback_versions['latest'] else "")

            print(f"  Latest stable Python: {stable_label}")
            print(f"  Latest Python release: {latest_label}")
        else:
            print("  Latest stable Python: Unknown (check failed)")
            print("  Latest Python release: Unknown (check failed)")
            self.logger.error_t(t"Could not determine Python versions")

    def _display_tstring_info(self) -> None:
        """Display t-string feature information."""
        print("  You're running Python 3.14+ - t-string template literals available!")
        print("  t-strings provide safer string interpolation than f-strings:")
        print("   - Template objects instead of immediate string evaluation")
        print("   - Controlled processing of interpolations")
        print("   - Automatic escaping prevents injection attacks")
        print("   - Better separation of code and template data")
        print("   - Template validation and introspection capabilities")

def check_python_versions(verbose_level: int = 0) -> None:
    """Check Python versions using PythonVersionChecker."""
    logger = Logger(__name__, verbose_level)

    # Get GitHub token from environment
    github_token = os.getenv('GITHUB_TOKEN')

    checker = PythonVersionChecker(logger, github_token)
    checker.check_and_display_versions()

# Configuration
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

# Logging Context Builder for t-strings
class LogContext:
    def __init__(self):
        self._data = {}
    
    def username(self, value: str):
        self._data['username'] = value
        return self
    
    def count(self, value: int):
        self._data['count'] = value
        return self
    
    def search_term(self, value: str):
        self._data['search_term'] = value
        return self
    
    def error(self, value: str):
        self._data['error'] = value
        return self
    
    def url(self, value: str):
        self._data['url'] = value
        return self
    
    def db_path(self, value: str):
        self._data['db_path'] = value
        return self
    
    def build(self):
        return self._data

def log_context():
    return LogContext()

# Template Message class for structured logging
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

# Logger with Python 3.14 t-string support
class Logger:
    def __init__(self, name: str = __name__, verbose_level: int = 0):
        self.logger = logging.getLogger(name)
        self.verbose_level = verbose_level

        # Configure logging based on verbosity level
        if verbose_level >= 2:
            level = logging.DEBUG
            show_logger_output = True
        elif verbose_level >= 1:
            level = logging.INFO
            show_logger_output = True
        else:
            level = logging.WARNING
            show_logger_output = False

        self.logger.setLevel(level)
        self.show_logger_output = show_logger_output

        # Only add handler if we want to show logging output
        if show_logger_output and not self.logger.handlers:
            handler = logging.StreamHandler()

            if verbose_level >= 2:
                # Detailed format for debug mode
                formatter = logging.Formatter(
                    '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s'
                )
            else:
                # Simpler format for info mode
                formatter = logging.Formatter('%(levelname)s: %(message)s')

            handler.setFormatter(formatter)
            self.logger.addHandler(handler)

    def _process_template_message(self, template: Template) -> str:
        """Process t-string template safely for logging."""
        msg = TemplateMessage(template)
        context = msg.context_dict

        if context and self.verbose_level >= 2:
            # Show context only in debug mode (vv)
            context_parts = []
            for k, v in context.items():
                if isinstance(v, str) and len(v) > 50:
                    context_parts.append(f"{k}={v[:47]}...")
                else:
                    context_parts.append(f"{k}={v!r}")
            return f"{msg.message} | {', '.join(context_parts)}"
        return msg.message

    def verbose_t(self, template: Template):
        """Log verbose details (only shown in -vv mode)."""
        if self.verbose_level >= 2:
            formatted = self._process_template_message(template)
            print(f" VERBOSE: {formatted}")

    def info_t(self, template: Template):
        """Log info with t-string template (shown in -v and -vv modes)."""
        if self.show_logger_output:
            formatted = self._process_template_message(template)
            self.logger.info(formatted)

    def debug_t(self, template: Template):
        """Log debug with t-string template (only in -vv mode)."""
        if self.verbose_level >= 2:
            formatted = self._process_template_message(template)
            self.logger.debug(formatted)

    def error_t(self, template: Template):
        """Log error with t-string template (always shown)."""
        formatted = self._process_template_message(template)
        self.logger.error(formatted)

# Custom Exception
class GitHubAPIError(Exception):
    """Base exception for GitHub API errors."""
    pass

# Database Manager with t-string SQL safety
class DatabaseManager:
    def __init__(self, db_path: str, logger: Logger):
        self.db_path = db_path
        self.logger = logger

    @contextmanager
    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        try:
            yield conn
        finally:
            conn.close()

    def _sanitize_sql_template(self, template: Template) -> Tuple[str, Tuple]:
        """Convert t-string template to safe parameterized SQL."""
        if not isinstance(template, Template):
            raise TypeError("t-string expected for SQL safety")

        parts = []
        params = []

        self.logger.verbose_t(t"Starting SQL template sanitization")

        for item in template:
            if isinstance(item, str):
                parts.append(item)
                self.logger.verbose_t(t"Added SQL literal part | text={item}")
            else:
                parts.append("?")  # Parameterized placeholder
                params.append(item.value)
                self.logger.verbose_t(t"Added SQL parameter | value={item.value}")

        query = "".join(parts)
        final_params = tuple(params)

        self.logger.verbose_t(t"SQL sanitization complete | query={query}, param_count={len(final_params)}")

        return query, final_params

    def setup_database(self):
        if os.path.exists(self.db_path):
            self.logger.verbose_t(t"Removing existing database | path={self.db_path}")
            os.remove(self.db_path)

        self.logger.verbose_t(t"Creating new database connection")

        with self.get_connection() as conn:
            cursor = conn.cursor()
            self.logger.verbose_t(t"Executing CREATE TABLE statement")

            # Static SQL - no need for t-string here
            cursor.execute("""
                CREATE TABLE repositories (
                    id INTEGER PRIMARY KEY,
                    name TEXT NOT NULL,
                    full_name TEXT NOT NULL,
                    html_url TEXT NOT NULL,
                    description TEXT,
                    language TEXT,
                    stars INTEGER DEFAULT 0
                )
            """)
            conn.commit()

            db_path = self.db_path
            self.logger.info_t(t"Database setup complete | path={db_path}")
            self.logger.verbose_t(t"Database table created with 7 columns")

    def store_repositories(self, repos: List[Dict[str, Any]]):
        self.logger.verbose_t(t"Starting repository storage | input_count={len(repos)}")

        with self.get_connection() as conn:
            cursor = conn.cursor()
            repo_data = []

            for i, repo in enumerate(repos):
                repo_entry = (
                    repo.get('name', 'Unknown'),
                    repo.get('full_name', ''),
                    repo.get('html_url', ''),
                    repo.get('description'),
                    repo.get('language'),
                    repo.get('stargazers_count', 0)
                )
                repo_data.append(repo_entry)

                if self.logger.verbose:
                    name = repo.get('name', 'Unknown')
                    stars = repo.get('stargazers_count', 0)
                    language = repo.get('language', 'None')
                    self.logger.verbose_t(t"Processing repo {i + 1} | name={name}, stars={stars}, language={language}")

            self.logger.verbose_t(t"Executing batch INSERT | rows={len(repo_data)}")

            cursor.executemany("""
                INSERT INTO repositories (name, full_name, html_url, description, language, stars)
                VALUES (?, ?, ?, ?, ?, ?)
            """, repo_data)
            conn.commit()

            # Use t-string for logging
            count = len(repo_data)
            self.logger.info_t(t"Repositories stored | count={count}")
            self.logger.verbose_t(t"Database commit successful")

    def search_repositories(self, search_term: str) -> List[Tuple[str, str, str]]:
        self.logger.verbose_t(t"Starting repository search | term={search_term}")

        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Demonstrate safe SQL with t-string template
            # This shows how t-strings can be processed safely for SQL
            search_pattern = f"%{search_term}%"
            self.logger.verbose_t(t"Created search pattern | pattern={search_pattern}")

            template = t"SELECT name, html_url, description FROM repositories WHERE name LIKE {search_pattern} OR description LIKE {search_pattern} ORDER BY stars DESC LIMIT 5"

            # Convert to safe parameterized query
            self.logger.verbose_t(t"Sanitizing SQL template")
            query, params = self._sanitize_sql_template(template)

            self.logger.verbose_t(t"Executing search query | query={query}")
            cursor.execute(query, params)
            results = cursor.fetchall()

            # Use t-string for logging
            result_count = len(results)
            self.logger.info_t(t"Search completed | count={result_count}, term={search_term}")

            if self.logger.verbose:
                for i, (name, url, desc) in enumerate(results):
                    desc_preview = (desc[:30] + "...") if desc and len(desc) > 30 else (desc or "No description")
                    self.logger.verbose_t(t"Search result {i + 1} | name={name}, desc={desc_preview}")

            return results

    # Optional version cache methods (if you want to persist version data)
    def setup_version_cache(self):
        """Setup version cache table."""
        self.logger.verbose_t(t"Setting up version cache table")

        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS version_cache (
                    repo TEXT PRIMARY KEY,
                    stable_version TEXT,
                    latest_version TEXT,
                    last_checked INTEGER,
                    status TEXT
                )
            """)
            conn.commit()

            self.logger.info_t(t"Version cache table setup complete")
            self.logger.verbose_t(t"Version cache table created with 5 columns")

    def cache_python_versions(self, stable: str, latest: str, status: str = "OK"):
        """Cache Python version information."""
        self.logger.verbose_t(t"Caching Python version data | stable={stable}, latest={latest}")

        with self.get_connection() as conn:
            cursor = conn.cursor()
            check_time = int(time.time())

            cursor.execute("""
                INSERT OR REPLACE INTO version_cache 
                (repo, stable_version, latest_version, last_checked, status)
                VALUES (?, ?, ?, ?, ?)
            """, ("python/cpython", stable, latest, check_time, status))
            conn.commit()

            self.logger.info_t(t"Python versions cached | stable={stable}, latest={latest}")

    def get_cached_python_versions(self) -> Optional[Dict[str, Any]]:
        """Get cached Python version information."""
        self.logger.verbose_t(t"Retrieving cached Python versions")

        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT stable_version, latest_version, last_checked, status 
                FROM version_cache WHERE repo = ?
            """, ("python/cpython",))

            row = cursor.fetchone()
            if row:
                cached_data = {
                    'stable_version': row[0],
                    'latest_version': row[1],
                    'last_checked': row[2],
                    'status': row[3]
                }
                self.logger.verbose_t(
                    t"Found cached versions | stable={row[0]}, latest={row[1]}, age_seconds={int(time.time()) - row[2]}")
                return cached_data
            else:
                self.logger.verbose_t(t"No cached Python versions found")

        return None

# GitHub Client with t-string logging
class GitHubClient:
    def __init__(self, config: Config, logger: Logger):
        self.config = config
        self.logger = logger
    
    def fetch_repositories(self, username: str, limit: int = 10) -> Optional[List[Dict[str, Any]]]:
        url = f"https://api.github.com/users/{username}/repos?per_page={limit}"
        
        # Use t-string for structured logging
        self.logger.info_t(t"Fetching from GitHub API | url={url}, username={username}")
        
        try:
            headers = {'User-Agent': 'SimpleGitHubManager/1.0'}
            if self.config.github_token:
                headers['Authorization'] = f'token {self.config.github_token}'
            
            request = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(request, timeout=self.config.timeout) as response:
                if response.status == 200:
                    data = json.loads(response.read().decode('utf-8'))
                    
                    # Use t-string for success logging
                    count = len(data)
                    self.logger.info_t(t"Successfully fetched repositories | count={count}, username={username}")
                    return data
                else:
                    raise GitHubAPIError(f"HTTP {response.status}")
                    
        except urllib.error.URLError as e:
            error_msg = str(e)
            self.logger.error_t(t"Network error | error={error_msg}, username={username}")
            raise GitHubAPIError(f"Network error: {e}")
        except json.JSONDecodeError as e:
            error_msg = str(e)
            self.logger.error_t(t"JSON decode error | error={error_msg}, username={username}")
            raise GitHubAPIError(f"Invalid JSON response: {e}")

# Main Application
class GitHubRepoManager:
    def __init__(self, config: Optional[Config] = None):
        self.config = config or Config.from_env()
        self.logger = Logger(__name__, verbose=self.config.verbose)  # Pass verbose flag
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

    # Much cleaner call now
    check_python_versions(args.verbose)




if __name__ == "__main__":
    main()
