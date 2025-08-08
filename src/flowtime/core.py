
import httpx
import pandas as pd
from datetime import datetime, timedelta
import os
import sys
import time
import json
from pathlib import Path

def compute_flow_time(org, project, days_back, types, out_path, resume=False, timeout=30):
    pat = os.getenv("AZURE_DEVOPS_PAT")
    if not pat:
        print("❌ Error: AZURE_DEVOPS_PAT environment variable not set")
        print("💡 Please set your Azure DevOps Personal Access Token:")
        print("   export AZURE_DEVOPS_PAT='your-token-here'")
        sys.exit(1)

    import base64
    
    # Azure DevOps requires Basic auth with PAT as username and empty password
    credentials = base64.b64encode(f"{pat}:".encode()).decode()
    headers = {
        "Authorization": f"Basic {credentials}",
        "Content-Type": "application/json"
    }

    # Azure DevOps WIQL requires date-only format (no time) for date comparisons
    cutoff = (datetime.now().replace(tzinfo=None) - timedelta(days=days_back)).strftime('%Y-%m-%d')
    url = f"{org}/{project}/_apis/wit/wiql?api-version=7.1"

    wiql = {
        "query": f"SELECT [System.Id], [System.WorkItemType], [System.Title], [System.ChangedDate] "
                 f"FROM WorkItems WHERE [System.WorkItemType] IN ({','.join([f'"{t}"' for t in types])}) "
                 f"AND [System.ChangedDate] >= '{cutoff}'"
    }

    # Resume functionality - check for partial results
    resume_file = f"{out_path}.resume.json"
    processed_ids = set()
    records = []
    
    if resume and Path(resume_file).exists():
        print(f"📂 Resuming from previous run: {resume_file}")
        with open(resume_file, 'r') as f:
            resume_data = json.load(f)
            records = resume_data.get('records', [])
            processed_ids = set(resume_data.get('processed_ids', []))
        print(f"✅ Loaded {len(records)} previously processed records")
    
    with httpx.Client(timeout=httpx.Timeout(timeout, read=timeout)) as client:
        try:
            res = client.post(url, headers=headers, json=wiql)
            res.raise_for_status()
        except httpx.HTTPStatusError as e:
            print(f"❌ HTTP Error {e.response.status_code}: {e.response.reason_phrase}")
            print(f"🔗 URL: {e.request.url}")
            
            if e.response.status_code == 401:
                print("🔐 Authentication failed. Please check:")
                print("   • Your AZURE_DEVOPS_PAT is set correctly")
                print("   • Your token has 'Work Items (read)' permissions")
                print("   • Your token hasn't expired")
            elif e.response.status_code == 403:
                # Check for specific Azure AD conditional access policy error
                if "VS403463" in e.response.text or "conditional access policy" in e.response.text.lower():
                    print("🛡️  Conditional Access Policy blocked the request.")
                    print("   This is an organizational security setting.")
                    print("   Contact your Azure DevOps administrator for:")
                    print("   • API access permissions for your account")
                    print("   • Conditional access policy exceptions for REST API")
                else:
                    print("🚫 Access forbidden. Please check:")
                    print("   • You have access to the specified project")
                    print("   • Your token has the required permissions")
            elif e.response.status_code == 404:
                print("🔍 Resource not found. Please check:")
                print(f"   • Organization URL: {org}")
                print(f"   • Project name: {project}")
            else:
                print(f"📄 Response: {e.response.text}")
            
            sys.exit(1)
        except httpx.RequestError as e:
            print(f"❌ Network Error: {e}")
            print("🌐 Please check your internet connection and the organization URL")
            sys.exit(1)
        ids = [item["id"] for item in res.json()["workItems"]]

        remaining_ids = [wid for wid in ids if wid not in processed_ids]
        print(f"📊 Found {len(ids)} work items. {len(remaining_ids)} remaining to process...")
        
        if not remaining_ids:
            print("✅ All work items already processed!")
        
        for i, wid in enumerate(remaining_ids, len(processed_ids) + 1):
            try:
                detail = client.get(f"{org}/_apis/wit/workitems/{wid}?api-version=7.1", headers=headers)
                detail.raise_for_status()
                
                data = detail.json()
                created = data["fields"].get("System.CreatedDate")
                closed = data["fields"].get("Microsoft.VSTS.Common.ClosedDate")
                records.append({
                    "ID": wid,
                    "Title": data["fields"].get("System.Title"),
                    "WorkItemType": data["fields"].get("System.WorkItemType"),
                    "CreatedDate": created,
                    "ClosedDate": closed,
                    "FlowTimeDays": (
                        (datetime.fromisoformat(closed) - datetime.fromisoformat(created)).days
                        if created and closed else None
                    )
                })
                processed_ids.add(wid)
                print(f"✅ {i}/{len(ids)}: Work item {wid}")
                
                # Save progress every 10 items
                if len(records) % 10 == 0:
                    save_progress(resume_file, records, processed_ids)
                    time.sleep(0.1)  # Brief pause to avoid rate limiting
                
            except httpx.TimeoutException:
                print(f"⏱️  {i}/{len(ids)}: Timeout fetching work item {wid} - saving progress and continuing")
                save_progress(resume_file, records, processed_ids)
                continue
            except httpx.HTTPStatusError as e:
                print(f"⚠️  {i}/{len(ids)}: Failed to fetch work item {wid} (HTTP {e.response.status_code})")
                continue
            except Exception as e:
                print(f"⚠️  {i}/{len(ids)}: Error processing work item {wid}: {e}")
                continue

    if not records:
        print("❌ No work items were successfully retrieved")
        sys.exit(1)
        
    print(f"✅ Successfully processed {len(records)} work items")
    
    # Final save and cleanup
    save_progress(resume_file, records, processed_ids)
    
    df = pd.DataFrame(records)
    df.to_csv(out_path, index=False)
    print(f"📁 Results saved to: {out_path}")
    
    # Clean up resume file on successful completion
    if Path(resume_file).exists():
        Path(resume_file).unlink()
        print(f"🧹 Cleaned up resume file")


def save_progress(resume_file, records, processed_ids):
    """Save progress to resume file"""
    resume_data = {
        'records': records,
        'processed_ids': list(processed_ids),
        'last_updated': datetime.now().isoformat()
    }
    with open(resume_file, 'w') as f:
        json.dump(resume_data, f, indent=2)
    print(f"💾 Progress saved: {len(records)} records, {len(processed_ids)} processed")
