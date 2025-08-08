# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

ADO Flow Time MVP is a Python tool for analyzing Azure DevOps work item flow time metrics. It provides CLI and dashboard interfaces for extracting work item data, calculating flow times (time from creation to closure), and visualizing the results.

## Architecture

The codebase follows a modular structure with three main components:

### Core Modules (`src/flowtime/`)

- **`cli.py`**: Command-line interface with argument parsing and mock data generation
- **`core.py`**: Azure DevOps API integration, WIQL query execution, and flow time calculation
- **`dashboard.py`**: Streamlit-based web dashboard for data visualization

### Data Flow

1. **Data Collection**: Uses Azure DevOps REST API with Personal Access Token authentication
2. **Query Generation**: Builds WIQL (Work Item Query Language) queries with proper date formatting
3. **Flow Time Calculation**: Computes days between work item creation and closure dates
4. **Export**: Outputs results to CSV format for analysis or dashboard consumption

### Key Design Patterns

- **Authentication**: Basic Auth with PAT as username, empty password
- **Error Handling**: Comprehensive HTTP error handling with specific Azure DevOps error codes (VS403463 for Conditional Access Policy)
- **Date Formatting**: WIQL requires date-only format (YYYY-MM-DD) without time components
- **Mock Data**: Built-in test data generation for development without Azure DevOps access

## Development Commands

### Environment Setup
```bash
poetry install
cp .env.example .env
# Edit .env and set AZURE_DEVOPS_PAT
```

### Running Tests
```bash
# Run all tests
poetry run pytest

# Run specific test
poetry run pytest tests/test_cli.py

# Run with verbose output
poetry run pytest -v

# Run tests matching pattern
poetry run pytest -k "mock_data"
```

### CLI Usage
```bash
# Direct CLI with real data
export AZURE_DEVOPS_PAT=your_pat_here
poetry run python -m src.flowtime.cli "https://dev.azure.com/YOUR-ORG" "YOUR-PROJECT" --output "flowtime.csv" --days-back 30 --types "Bug,User Story"

# Using enhanced mock data (realistic patterns, no Azure DevOps access needed)
poetry run python -m src.flowtime.cli "https://dev.azure.com/YOUR-ORG" "YOUR-PROJECT" --output "test.csv" --mock

# Resume interrupted runs (handles timeouts gracefully)
poetry run python -m src.flowtime.cli "https://dev.azure.com/YOUR-ORG" "YOUR-PROJECT" --resume --timeout 60

# Claude Code slash command (configure defaults in .claude/commands/flowtime.sh first)
/flowtime --mock
/flowtime --days-back 7 --types "Bug,User Story"
/flowtime --resume --timeout 60
```

### Dashboard
```bash
poetry run streamlit run src/flowtime/dashboard.py
```

## Configuration

### Required Environment Variables
- `AZURE_DEVOPS_PAT`: Azure DevOps Personal Access Token with Work Items (read) permissions

### Default Configuration (.claude/commands/flowtime.sh)
Update these default values before using the slash command:
- `ORG`: Your Azure DevOps organization URL
- `PROJECT`: Your project name  
- `DAYS_BACK`: Default lookback period (currently 2)
- `TYPES`: Default work item types (currently "Bug")

## Testing Strategy

The test suite focuses on:

### Mock Data Generation Testing
- Validates CSV output format and content
- Tests work item type filtering
- Verifies flow time calculations

### WIQL Query Testing  
- Ensures proper date formatting (YYYY-MM-DD only)
- Validates work item type escaping and quoting
- Tests query structure and field selection

### API Error Handling Testing
- Mocks HTTP responses to test error scenarios
- Validates authentication failure handling
- Tests Azure AD Conditional Access Policy detection

## Performance & Reliability Improvements

### Timeout Handling
- **Configurable timeouts**: `--timeout` parameter (default: 30s)
- **Individual request timeouts**: Each work item API call has timeout protection
- **Graceful degradation**: Failed requests are logged but don't stop the entire process

### Progress Resumption
- **Automatic progress saving**: Every 10 processed items saved to `.resume.json` file
- **Resume capability**: `--resume` flag continues from last successful checkpoint
- **Cleanup on completion**: Resume files automatically deleted when run completes successfully

### Enhanced Mock Data
- **Realistic patterns**: Based on live Azure DevOps data patterns (394 items over 2 days)
- **Proper ID ranges**: Work item IDs in observed range (1.8M - 2.0M+)
- **Distribution modeling**: 70% closed items, 30% active (realistic workflow states)
- **Flow time variance**: 1-21 day flow times with realistic state transitions
- **Anonymized content**: Sensitive information redacted, generic bug/story titles

## Important Implementation Details

### Date Format Requirements
Azure DevOps WIQL queries require date-only format (YYYY-MM-DD) without time components. The code uses:
```python
cutoff = (datetime.now().replace(tzinfo=None) - timedelta(days=days_back)).strftime('%Y-%m-%d')
```

### Authentication Pattern
```python
credentials = base64.b64encode(f"{pat}:".encode()).decode()
headers = {"Authorization": f"Basic {credentials}"}
```

### Flow Time Calculation
Only closed work items have flow time calculated:
```python
flow_time_days = (closed_date - created_date).days if both_dates_exist else None
```

### Error Code Handling
- **401**: Authentication issues (invalid/expired PAT)
- **403**: Access forbidden or Conditional Access Policy (VS403463)
- **404**: Resource not found (org/project doesn't exist)

## Security Considerations

- PAT tokens are read from environment variables only
- CSV output files are gitignored to prevent data leakage
- No hardcoded credentials or sensitive data in source code
- Token validation happens at runtime with clear error messages