"""GitHub API client and version checking functionality."""
import urllib.request
import urllib.error
import json
import subprocess
import time
import re
import sys
import os
from typing import Optional, List, Dict, Any, Tuple

from github_repo_manager.config import Config
from github_repo_manager.logging import Logger
from github_repo_manager.models import GitHubAPIError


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


class PythonVersionChecker:
    def __init__(self, logger: Logger, github_token: Optional[str] = None):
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

            cmd_str = ' '.join(cmd)
            self.logger.verbose_t(t"Executing git command | command={cmd_str}")

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30,
                env={'GIT_TERMINAL_PROMPT': '0'}
            )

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

            self.logger.verbose_t(t"Making API request | headers_count={len(headers)}")

            request = urllib.request.Request(url, headers=headers)

            with urllib.request.urlopen(request, timeout=15) as response:
                response_size = len(response.read())
                response.seek(0)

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

    def check_and_display_versions(self) -> None:
        """Complete version checking workflow with display."""
        print("  Checking Python versions...")

        current_version = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
        print(f"  Current Python version: {current_version}")
        self.logger.info_t(t"Checking Python versions | current={current_version}")

        if self.logger.verbose_level > 0:
            if not self.github_token:
                print("  Consider setting GITHUB_TOKEN to avoid rate limits")
                self.logger.info_t(t"No GitHub token found - may hit rate limits")

        FALLBACK_VERSIONS = {
            'stable': '3.13.7',
            'latest': '3.14.0rc3'
        }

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
            self.logger.error_t(t"All version check strategies failed, using fallback")
            print("  All version check strategies failed")
            latest_stable = FALLBACK_VERSIONS['stable']
            latest_any = FALLBACK_VERSIONS['latest']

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