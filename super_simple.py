#!/usr/bin/env python
# Compact GitHub Repository Manager - Python 3.14 t-string Demo

import sqlite3
import json
import urllib.request
import argparse
import sys
import re
import subprocess
import logging
from string.templatelib import Template

def check_python_version():
    """Ensures the script is running on Python 3.14+."""
    if sys.version_info < (3, 14):
        print(f"Error: This script requires Python 3.14+ for t-strings.")
        print(f"You are using: {sys.version}")
        sys.exit(1)

def get_latest_python_versions():
    """Fetches and displays the latest Python versions using a git command."""
    print("  Checking Python versions...")
    print(f"  Current Python version: {sys.version.split()[0]}")
    try:
        # Use git ls-remote to find all version tags from the cpython repo
        cmd = ['git', 'ls-remote', '--tags', '--sort=v:refname', 'https://github.com/python/cpython']
        output = subprocess.check_output(cmd, text=True, timeout=15, stderr=subprocess.DEVNULL)
        
        # Process the tags to find the latest stable and latest overall release
        all_tags = [line.split('refs/tags/v')[-1] for line in output.strip().split('\n')]
        all_tags = [re.sub(r'\^\{\}$', '', tag) for tag in all_tags]
        stable_tags = [tag for tag in all_tags if not re.search(r'[a-zA-Z]', tag)]
        
        logging.info(f"Git strategy successful, found {len(stable_tags)} stable tags.")
        print(f"  Latest stable Python: {stable_tags[-1] if stable_tags else 'N/A'}")
        print(f"  Latest Python release: {all_tags[-1] if all_tags else 'N/A'}")
    except Exception as e:
        logging.error(f"Could not fetch Python versions via git: {e}")
        print("  All version check strategies failed")
        print("  Latest stable Python: 3.13.7 (fallback)")
        print("  Latest Python release: 3.14.0rc3 (fallback)")

def fetch_github_repos(username, token=None):
    """Fetches a list of repositories for a given GitHub username."""
    url = f"https://api.github.com/users/{username}/repos?per_page=50"
    headers = {'User-Agent': 'CompactGitHubManager/1.0'}
    if token:
        headers['Authorization'] = f'Bearer {token}'
    
    logging.info(f"Fetching repos for '{username}'")
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=10) as response:
            if response.status == 200:
                repos = json.loads(response.read().decode())
                logging.info(f"Successfully fetched {len(repos)} repositories.")
                return repos
            logging.error(f"GitHub API error: HTTP {response.status}")
    except Exception as e:
        logging.error(f"Failed to fetch repos: {e}")
    return []

def sanitize_sql_template(template: Template):
    """
    Demonstrates t-string safety by converting a template into a parameterized
    SQL query, preventing SQL injection.
    """
    query_parts, params = [], []
    for item in template:
        if isinstance(item, str):
            query_parts.append(item)
        else:  # This is an Interpolation object from the t-string
            query_parts.append('?')
            params.append(item.value)
    return "".join(query_parts), tuple(params)

def main():
    # 1. Check Python version and parse command-line arguments
    check_python_version()
    parser = argparse.ArgumentParser(description="Compact GitHub repo manager & t-string demo.")
    parser.add_argument('--username', default='octocat', help='GitHub username')
    parser.add_argument('--search-term', default='hello', help='Term to search for in repos')
    parser.add_argument('-v', '--verbose', action='count', default=0, help='-v for info, -vv for debug')
    args = parser.parse_args()

    # 2. Configure logging based on verbosity
    log_level = logging.WARNING
    if args.verbose == 1: log_level = logging.INFO
    elif args.verbose >= 2: log_level = logging.DEBUG
    logging.basicConfig(level=log_level, format='%(levelname)s: %(message)s')

    # 3. Run the version checking demo and fetch repositories
    get_latest_python_versions()
    print("-" * 60)
    repos = fetch_github_repos(args.username)
    if not repos:
        print("Could not retrieve repositories. Exiting.")
        return

    # 4. Set up an in-memory database and store the fetched repositories
    with sqlite3.connect(':memory:') as conn:
        cursor = conn.cursor()
        cursor.execute("CREATE TABLE repos (name TEXT, desc TEXT, url TEXT, stars INTEGER)")
        
        repo_data = [(r.get('name'), r.get('description'), r.get('html_url'), r.get('stargazers_count', 0)) for r in repos]
        cursor.executemany("INSERT INTO repos VALUES (?, ?, ?, ?)", repo_data)
        logging.info(f"Stored {len(repo_data)} repos in the database.")

        # 5. Use a t-string for a safe, searchable SQL query
        search_pattern = f"%{args.search_term}%"
        sql_template = t"SELECT name, desc, url FROM repos WHERE name LIKE {search_pattern} OR desc LIKE {search_pattern} ORDER BY stars DESC LIMIT 5"
        
        safe_query, params = sanitize_sql_template(sql_template)
        logging.debug(f"Executing safe SQL: '{safe_query}' with params {params}")
        
        results = cursor.execute(safe_query, params).fetchall()

        # 6. Display the final search results
        print(f"\nFound {len(results)} repositories matching '{args.search_term}':\n")
        if results:
            for name, desc, url in results:
                desc_preview = (desc[:70] + '...') if desc and len(desc) > 70 else (desc or "No description")
                print(f"• {name}\n  URL: {url}\n  Desc: {desc_preview}\n")
        else:
            print("No matching repositories were found.")

if __name__ == "__main__":
    main()
