
# ADO Flow Time MVP

A Python tool for analyzing Azure DevOps work item flow time metrics.

## Setup

```bash
poetry install
cp .env.example .env
# Edit .env and set your AZURE_DEVOPS_PAT
```

## Usage

### CLI (Direct)
```bash
export AZURE_DEVOPS_PAT=your_pat_here
poetry run python -m src.flowtime.cli "https://dev.azure.com/YOUR-ORG" "YOUR-PROJECT" --output "flowtime.csv" --days-back 30 --types "Bug,User Story"
```

### CLI (Slash Command)
```bash
# Configure defaults in .claude/commands/flowtime.sh first
/flowtime --mock                                    # Test with mock data
/flowtime --days-back 7 --types "Bug,User Story"   # Real data
```

### Mock Data (Testing)
```bash
# Generate test data without Azure DevOps access
poetry run python -m src.flowtime.cli "https://dev.azure.com/YOUR-ORG" "YOUR-PROJECT" --output "test.csv" --mock
```

## Run Dashboard

```bash
poetry run streamlit run src/flowtime/dashboard.py
```

## Features

- ✅ Azure DevOps API integration with proper authentication
- ✅ WIQL query generation for work item retrieval
- ✅ Flow time calculation (creation to closure)
- ✅ CSV export for further analysis
- ✅ Mock data generation for testing
- ✅ Comprehensive error handling
- ✅ Claude Code slash command integration

## Environment Variables

- `AZURE_DEVOPS_PAT`: Your Azure DevOps Personal Access Token with Work Items (read) permissions
