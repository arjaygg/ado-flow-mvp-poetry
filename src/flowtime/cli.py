import argparse
import csv
import json
from datetime import datetime
from .core import compute_flow_time

def generate_mock_data(types, output_path):
    """Generate realistic mock flow time data based on live Azure DevOps patterns"""
    import random
    from datetime import datetime, timedelta
    
    # Generate realistic work item IDs in the range observed from live data
    base_ids = list(range(1800000, 2026000, 1000))  # Pattern observed: 18xxxxx to 20xxxxx
    random.shuffle(base_ids)
    
    # Realistic bug titles (anonymized)
    bug_titles = [
        "Authentication service intermittent failures",
        "Database connection timeout in production", 
        "UI component rendering incorrectly on mobile",
        "Memory leak in background service",
        "API response validation error",
        "Null reference exception in data processing",
        "Performance degradation in search functionality",
        "Configuration loading error on startup",
        "Cache invalidation not working correctly",
        "Logging service throwing exceptions",
        "File upload validation bypassed",
        "Session timeout handling incorrect",
        "Data synchronization race condition",
        "Error handling missing in payment flow",
        "Incorrect date format in reports"
    ]
    
    story_titles = [
        "Implement enhanced user dashboard",
        "Add multi-factor authentication support",
        "Create automated reporting system",
        "Enhance search and filtering capabilities", 
        "Implement data export functionality",
        "Add user preference management",
        "Create audit trail functionality",
        "Implement notification system",
        "Add bulk operations support",
        "Create admin configuration panel"
    ]
    
    mock_data = []
    
    # Generate varying number of items based on type distribution from live data
    for i, type_name in enumerate(types):
        if type_name == "Bug":
            # Generate 50-80 bugs (realistic range based on 394 total for 2 days)
            count = random.randint(50, 80) 
            titles = bug_titles
        else:
            # Generate 20-40 other items 
            count = random.randint(20, 40)
            titles = story_titles
            
        for j in range(count):
            work_id = str(base_ids[i * 100 + j] + random.randint(1, 999))
            
            # Create dates with realistic patterns (last 2-30 days)
            created_days_ago = random.randint(2, 30)
            created_date = datetime.now() - timedelta(days=created_days_ago)
            
            # 70% of items are closed, 30% still active (realistic distribution)
            is_closed = random.random() < 0.7
            
            title = random.choice(titles)
            
            state_transitions = [
                {"to_state": "New", "date": created_date.isoformat() + "Z"}
            ]
            
            # Add Active transition (usually 1-3 days after creation)
            active_date = created_date + timedelta(days=random.randint(1, 3), 
                                                   hours=random.randint(8, 17))
            state_transitions.append({
                "to_state": "Active", 
                "date": active_date.isoformat() + "Z"
            })
            
            current_state = "Active"
            
            if is_closed:
                # Add closure (realistic flow time: 1-21 days from creation)
                flow_days = random.randint(1, 21)
                closed_date = created_date + timedelta(days=flow_days, 
                                                       hours=random.randint(8, 17))
                
                # Sometimes add Resolved before Closed
                if random.random() < 0.4:
                    resolved_date = closed_date - timedelta(hours=random.randint(2, 24))
                    state_transitions.append({
                        "to_state": "Resolved",
                        "date": resolved_date.isoformat() + "Z"
                    })
                
                state_transitions.append({
                    "to_state": "Closed",
                    "date": closed_date.isoformat() + "Z"
                })
                current_state = "Closed"
            
            mock_data.append({
                "id": work_id,
                "title": title,
                "type": type_name,
                "created_date": created_date.isoformat() + "Z",
                "current_state": current_state,
                "state_transitions": state_transitions
            })
    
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
    parser.add_argument("--resume", action="store_true", help="Resume from previous interrupted run")
    parser.add_argument("--timeout", type=int, default=30, help="HTTP timeout in seconds (default: 30)")
    
    args = parser.parse_args()
    
    if args.mock:
        generate_mock_data(args.types.split(","), args.output)
    else:
        compute_flow_time(args.org, args.project, args.days_back, args.types.split(","), args.output, 
                         resume=args.resume, timeout=args.timeout)

if __name__ == "__main__":
    main()
