import argparse
import csv
import json
from datetime import datetime
from .core import compute_flow_time

def generate_mock_data(types, output_path):
    """Generate mock flow time data for testing without Azure DevOps connectivity"""
    # Sample test data from user (simplified for processing)
    mock_data = [
        {
            "id": "12345",
            "title": "Implement user authentication",
            "type": "User Story",
            "created_date": "2024-01-15T10:30:00Z",
            "current_state": "Closed",
            "state_transitions": [
                {"to_state": "New", "date": "2024-01-15T10:30:00Z"},
                {"to_state": "Active", "date": "2024-01-16T09:00:00Z"},
                {"to_state": "Resolved", "date": "2024-01-20T15:30:00Z"},
                {"to_state": "Closed", "date": "2024-01-22T11:00:00Z"}
            ]
        },
        {
            "id": "12346",
            "title": "Fix login validation bug",
            "type": "Bug",
            "created_date": "2024-01-18T14:20:00Z",
            "current_state": "Closed",
            "state_transitions": [
                {"to_state": "New", "date": "2024-01-18T14:20:00Z"},
                {"to_state": "Active", "date": "2024-01-19T08:30:00Z"},
                {"to_state": "Closed", "date": "2024-01-19T16:45:00Z"}
            ]
        },
        {
            "id": "12347",
            "title": "Add password reset functionality",
            "type": "User Story",
            "created_date": "2024-01-10T11:15:00Z",
            "current_state": "Closed",
            "state_transitions": [
                {"to_state": "New", "date": "2024-01-10T11:15:00Z"},
                {"to_state": "Active", "date": "2024-01-12T10:00:00Z"},
                {"to_state": "Resolved", "date": "2024-01-25T14:30:00Z"},
                {"to_state": "Closed", "date": "2024-01-26T09:15:00Z"}
            ]
        },
        {
            "id": "12348",
            "title": "Database connection timeout",
            "type": "Bug",
            "created_date": "2024-01-20T16:45:00Z",
            "current_state": "Active",
            "state_transitions": [
                {"to_state": "New", "date": "2024-01-20T16:45:00Z"},
                {"to_state": "Active", "date": "2024-01-21T09:00:00Z"}
            ]
        }
    ]
    
    # Process mock data to calculate flow times
    records = []
    for item in mock_data:
        if item["type"] not in types:
            continue
            
        created_date = item["created_date"]
        closed_date = None
        
        # Find closed date from state transitions
        for transition in item["state_transitions"]:
            if transition["to_state"] in ["Closed", "Done", "Resolved"]:
                closed_date = transition["date"]
                break
        
        # Calculate flow time if item is closed
        flow_time_days = None
        if closed_date:
            created = datetime.fromisoformat(created_date.replace('Z', '+00:00'))
            closed = datetime.fromisoformat(closed_date.replace('Z', '+00:00'))
            flow_time_days = (closed - created).days
        
        records.append({
            "ID": item["id"],
            "Title": item["title"],
            "WorkItemType": item["type"],
            "CreatedDate": created_date,
            "ClosedDate": closed_date,
            "FlowTimeDays": flow_time_days
        })
    
    # Write to CSV
    with open(output_path, 'w', newline='', encoding='utf-8') as csvfile:
        if records:
            fieldnames = records[0].keys()
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(records)
    
    print(f"Mock data generated successfully: {len(records)} records written to {output_path}")
    return len(records)

def main():
    parser = argparse.ArgumentParser(description="Compute Flow Time metrics from Azure DevOps")
    parser.add_argument("org", help="Azure DevOps organization URL, e.g., https://dev.azure.com/your-org")
    parser.add_argument("project", help="Azure DevOps project name")
    parser.add_argument("--output", "-o", default="flowtime.csv", help="Output CSV file path")
    parser.add_argument("--days-back", "-d", type=int, default=90, help="Number of days to look back")
    parser.add_argument("--types", "-t", default="User Story,Bug,Product Backlog Item", 
                       help="Comma-separated work item types")
    parser.add_argument("--mock", action="store_true", help="Generate mock data for testing (bypasses Azure DevOps API)")
    
    args = parser.parse_args()
    
    if args.mock:
        generate_mock_data(args.types.split(","), args.output)
    else:
        compute_flow_time(args.org, args.project, args.days_back, args.types.split(","), args.output)

if __name__ == "__main__":
    main()
