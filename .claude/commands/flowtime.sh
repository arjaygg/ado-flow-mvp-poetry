#!/bin/bash

# FlowTime - Azure DevOps Flow Time Analysis
# Usage: /flowtime [--mock] [--days-back N] [--types "Bug,Story"] [--output file.csv]

set -e

# Default values - CHANGE THESE TO YOUR ORGANIZATION
ORG="https://dev.azure.com/YOUR-ORG"
PROJECT="YOUR-PROJECT"
OUTPUT="flowtime.csv"
DAYS_BACK=2
TYPES="Bug"
MOCK_FLAG=""
RESUME_FLAG=""
TIMEOUT=30

# Parse arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --mock)
            MOCK_FLAG="--mock"
            shift
            ;;
        --days-back)
            DAYS_BACK="$2"
            shift 2
            ;;
        --types)
            TYPES="$2"
            shift 2
            ;;
        --output)
            OUTPUT="$2"
            shift 2
            ;;
        --resume)
            RESUME_FLAG="--resume"
            shift
            ;;
        --timeout)
            TIMEOUT="$2"
            shift 2
            ;;
        --help|-h)
            echo "FlowTime - Azure DevOps Flow Time Analysis"
            echo ""
            echo "Usage: /flowtime [options]"
            echo ""
            echo "Options:"
            echo "  --mock              Use mock data instead of real Azure DevOps API"
            echo "  --days-back N       Look back N days (default: 2)"
            echo "  --types \"Bug,Story\" Work item types to analyze (default: \"Bug\")"
            echo "  --output file.csv   Output CSV file (default: flowtime.csv)"
            echo "  --resume            Resume from previous interrupted run"
            echo "  --timeout N         HTTP timeout in seconds (default: 30)"
            echo "  --help, -h          Show this help message"
            echo ""
            echo "Examples:"
            echo "  /flowtime                                    # Basic usage with defaults"
            echo "  /flowtime --mock                            # Use mock data"
            echo "  /flowtime --days-back 7 --types \"Bug,Story\" # Last 7 days, bugs and stories"
            echo "  /flowtime --output my-report.csv            # Custom output file"
            echo "  /flowtime --resume --timeout 60             # Resume with longer timeout"
            exit 0
            ;;
        *)
            echo "Unknown option: $1"
            echo "Use --help for usage information"
            exit 1
            ;;
    esac
done

echo "🚀 Running FlowTime Analysis..."
echo "📊 Organization: $ORG"
echo "📁 Project: $PROJECT"
echo "📅 Days back: $DAYS_BACK"
echo "🏷️  Types: $TYPES"
echo "📄 Output: $OUTPUT"

if [[ -n "$MOCK_FLAG" ]]; then
    echo "🧪 Using mock data"
fi

echo ""

# Run the FlowTime CLI
poetry run python -m src.flowtime.cli "$ORG" "$PROJECT" --output "$OUTPUT" --days-back "$DAYS_BACK" --types "$TYPES" --timeout "$TIMEOUT" $MOCK_FLAG $RESUME_FLAG