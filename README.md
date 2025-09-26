# GitHub Repository Manager - Learning Variants

This repository contains multiple implementations of a GitHub repository manager, designed for learning different Python architectural patterns using Python 3.14's t-string template literals.

## Project Structure

### TODO Cleanup needed, restructure the guide to make it easier to read

## Variants

### 1. **Simplified Flat File** (`simplified_flat_file/`)
Perfect starting point - everything in one file:
- All components in `simple_github_manager.py`
- Same patterns and concepts as multi-file versions
- Easy to understand the full flow
- Great for learning t-string concepts

### 2. **Simplified Multi-file** (`simplified_multifile/`)
Clean architectural separation:
- Organized into logical modules
- Clean separation of concerns  
- Template-based string handling
- Context logging patterns
- Production-ready structure

### 3. **Advanced Goal** (`advanced_goal/`)
Full-featured implementation:
- Comprehensive error handling and retries
- Advanced logging with structured context
- Pagination support
- Configuration management
- Interactive CLI interface

## Requirements

- **Python 3.14+** (required for t-string template literals)
- **uv** package manager

## Quick Start

### Option 1: Use the convenience runner (recommended for trying out)

```bash
# From the project root directory
cd simplified_multifile
uv sync
cd ..
python run.py
```

### Option 2: Work within a specific variant
```
# Navigate to your chosen variant
cd simplified_multifile

# Install dependencies and activate environment
uv sync

# Run the application
uv run python -m github_repo_manager

# Or run with options
uv run python -m github_repo_manager -v --username octocat --search-term python
```

## Development Workflow

### For Browsing/Overview

Open the top-level directory in your file manager or IDE to see all variants.

### For Active Development

- Open PyCharm in the specific variant directory:

    ```bash
    cd simplified_multifile
    pycharm .  # or your preferred IDE
    ```
- PyCharm will automatically detect the pyproject.toml and set up the uv environment
- Run configurations in PyCharm:
    - Set working directory to the project root
    - Use uv run python -m github_repo_manager as the command
## Environment Setup

Each variant has its own isolated environment:

```bash
# Set up any variant
cd simplified_multifile
uv sync

# Add development dependencies (if needed)
uv add --dev pytest black mypy

# Run with different verbosity levels
uv run python -m github_repo_manager -v          # Info mode
uv run python -m github_repo_manager -vv         # Debug mode
uv run python -m github_repo_manager -vv --username microsoft --search-term typescript

```
## Learning Path

- Start with simplified_flat_file/
    - Understand the core concepts
    - See how t-strings work in practice
    - Learn the overall application flow
- Move to simplified_multifile/
    - Understand separation of concerns
    - See how modules interact
    - Learn project structure patterns
- Explore advanced_goal/
    - ...

## Features Demonstrated

- Python 3.14 t-string template literals (PEP 750)
- Safe SQL query construction with parameterization
- Structured logging with context extraction
- GitHub API integration with error handling
- SQLite database operations
- Command-line interface design
- Modular architecture patterns

## Configuration

- Set environment variables for enhanced functionality:
```bash
export GITHUB_TOKEN="your_github_token"  # Avoid rate limiting
export DB_FILE="custom_repos.db"         # Custom database location
```

## Example Usage

```bash
# Basic usage
uv run python -m github_repo_manager

# With custom parameters
uv run python -m github_repo_manager --username microsoft --search-term python -v

# Maximum verbosity for learning
uv run python -m github_repo_manager -vv --username octocat --search-term hello
```

The application will:
- Check your Python version (requires 3.14+)
- Fetch the latest Python release information
- Demonstrate t-string template safety features
- Fetch GitHub repositories
- Store them in SQLite with safe SQL generation
- Perform searches with structured logging

Perfect for learning modern Python patterns and the new t-string functionality!

