"""Database management for GitHub Repository Manager."""
import sqlite3
import os
import time
from contextlib import contextmanager
from typing import List, Dict, Any, Tuple, Optional
from string.templatelib import Template

from github_repo_manager.logging import Logger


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

                if self.logger.verbose_level > 0:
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

            if self.logger.verbose_level > 0:
                for i, (name, url, desc) in enumerate(results):
                    desc_preview = (desc[:30] + "...") if desc and len(desc) > 30 else (desc or "No description")
                    self.logger.verbose_t(t"Search result {i + 1} | name={name}, desc={desc_preview}")

            return results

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