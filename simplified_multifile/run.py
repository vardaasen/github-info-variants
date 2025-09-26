"""Entry point script for GitHub Repository Manager."""
from github_repo_manager.main import GitHubRepoManager

def main():
    """Run the application."""
    app = GitHubRepoManager()
    app.run(username="octocat", search_term="hello")

if __name__ == "__main__":
    main()
