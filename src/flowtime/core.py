
import httpx
import pandas as pd
from datetime import datetime, timedelta
import os
import sys

def compute_flow_time(org, project, days_back, types, out_path):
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

    with httpx.Client() as client:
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

        records = []
        print(f"📊 Found {len(ids)} work items. Fetching details...")
        
        for i, wid in enumerate(ids, 1):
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
                print(f"✅ {i}/{len(ids)}: Work item {wid}")
                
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
    
    df = pd.DataFrame(records)
    df.to_csv(out_path, index=False)
    print(f"📁 Results saved to: {out_path}")
