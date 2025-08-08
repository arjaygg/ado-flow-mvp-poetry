import pytest
import tempfile
import os
import csv
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock
from src.flowtime.cli import generate_mock_data
from src.flowtime.core import compute_flow_time


def test_generate_mock_data():
    """Test that mock data generation works correctly"""
    with tempfile.TemporaryDirectory() as temp_dir:
        output_path = os.path.join(temp_dir, "test_output.csv")
        
        # Generate mock data for bugs only
        result = generate_mock_data(["Bug"], output_path)
        
        # Should return 2 (number of Bug records)
        assert result == 2
        
        # File should exist
        assert os.path.exists(output_path)
        
        # Read and verify CSV content
        with open(output_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            
        assert len(rows) == 2
        for row in rows:
            assert row['WorkItemType'] == 'Bug'
            assert 'ID' in row
            assert 'Title' in row
            assert 'CreatedDate' in row


def test_generate_mock_data_all_types():
    """Test mock data generation with all work item types"""
    with tempfile.TemporaryDirectory() as temp_dir:
        output_path = os.path.join(temp_dir, "test_output.csv")
        
        # Generate mock data for all types
        result = generate_mock_data(["User Story", "Bug"], output_path)
        
        # Should return 4 (all records)
        assert result == 4
        
        # Read and verify CSV content
        with open(output_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            
        assert len(rows) == 4
        
        # Check we have both types
        types = {row['WorkItemType'] for row in rows}
        assert 'Bug' in types
        assert 'User Story' in types


def test_date_format_in_wiql_query():
    """Test that the WIQL query uses correct date format (date-only, no time)"""
    
    # Mock httpx.Client to capture the request without actually making it
    with patch('src.flowtime.core.httpx.Client') as mock_client:
        mock_context = MagicMock()
        mock_client.return_value.__enter__.return_value = mock_context
        
        # Mock the response with some work items to avoid sys.exit
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"workItems": [{"id": 123}]}
        mock_context.post.return_value = mock_response
        
        # Mock the individual work item response
        mock_detail_response = MagicMock()
        mock_detail_response.status_code = 200
        mock_detail_response.json.return_value = {
            "fields": {
                "System.Title": "Test Bug",
                "System.WorkItemType": "Bug",
                "System.CreatedDate": "2024-01-01T10:00:00Z",
                "Microsoft.VSTS.Common.ClosedDate": "2024-01-02T15:00:00Z"
            }
        }
        mock_context.get.return_value = mock_detail_response
        
        # Mock environment variable and suppress print/sys.exit
        with patch.dict(os.environ, {'AZURE_DEVOPS_PAT': 'fake-token'}):
            with patch('builtins.print'):  # Suppress print statements
                with tempfile.TemporaryDirectory() as temp_dir:
                    output_path = os.path.join(temp_dir, "test.csv")
                    
                    # Call the function
                    compute_flow_time(
                        "https://dev.azure.com/test", 
                        "TestProject", 
                        2, 
                        ["Bug"], 
                        output_path
                    )
                    
                    # Verify the POST request was made with correct WIQL query
                    assert mock_context.post.called
                    call_args = mock_context.post.call_args
                    
                    # Extract the WIQL query from the request
                    wiql_data = call_args[1]['json']  # The json parameter
                    query = wiql_data['query']
                    
                    # Verify the date format is YYYY-MM-DD (no time component)
                    # The query should contain a date like '2025-08-06' not '2025-08-06T12:01:22.040711'
                    import re
                    date_match = re.search(r">= '(\d{4}-\d{2}-\d{2})'", query)
                    assert date_match is not None, f"Date not found in query: {query}"
                    
                    date_str = date_match.group(1)
                    
                    # Verify it's a valid date format (YYYY-MM-DD)
                    try:
                        parsed_date = datetime.strptime(date_str, '%Y-%m-%d')
                        assert isinstance(parsed_date, datetime)
                    except ValueError:
                        pytest.fail(f"Invalid date format in WIQL query: {date_str}")
                    
                    # Verify the date is approximately 2 days back
                    expected_date = datetime.now() - timedelta(days=2)
                    assert abs((parsed_date.date() - expected_date.date()).days) <= 1


def test_wiql_query_structure():
    """Test that the WIQL query has correct structure and escaping"""
    
    with patch('src.flowtime.core.httpx.Client') as mock_client:
        mock_context = MagicMock()
        mock_client.return_value.__enter__.return_value = mock_context
        
        # Mock response with work items to avoid sys.exit
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"workItems": [{"id": 456}]}
        mock_context.post.return_value = mock_response
        
        # Mock individual work item response
        mock_detail_response = MagicMock()
        mock_detail_response.status_code = 200
        mock_detail_response.json.return_value = {
            "fields": {
                "System.Title": "Test Story",
                "System.WorkItemType": "User Story",
                "System.CreatedDate": "2024-01-01T10:00:00Z"
            }
        }
        mock_context.get.return_value = mock_detail_response
        
        with patch.dict(os.environ, {'AZURE_DEVOPS_PAT': 'fake-token'}):
            with patch('builtins.print'):  # Suppress print statements
                with tempfile.TemporaryDirectory() as temp_dir:
                    output_path = os.path.join(temp_dir, "test.csv")
                    
                    # Test with multiple work item types
                    compute_flow_time(
                        "https://dev.azure.com/test", 
                        "TestProject", 
                        7, 
                        ["Bug", "User Story"], 
                        output_path
                    )
                    
                    # Verify the query structure
                    call_args = mock_context.post.call_args
                    wiql_data = call_args[1]['json']
                    query = wiql_data['query']
                    
                    # Check that work item types are properly quoted
                    assert '"Bug"' in query
                    assert '"User Story"' in query
                    
                    # Check query structure
                    assert "SELECT [System.Id], [System.WorkItemType], [System.Title], [System.ChangedDate]" in query
                    assert "FROM WorkItems WHERE" in query
                    assert "[System.WorkItemType] IN" in query
                    assert "[System.ChangedDate] >=" in query