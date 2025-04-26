import io
import os
import sys
import unittest
from unittest.mock import MagicMock, patch

# Add source directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), "../../src/process_results"))

# Import the Lambda handler
import app


class TestProcessResults(unittest.TestCase):
    """Unit tests for the process_results Lambda function"""

    @patch.dict(
        os.environ,
        {
            "CROSS_ACCOUNT_ROLE_ARN": "arn:aws:iam::123456789012:role/test-role",
            "CROSS_ACCOUNT_BUCKET": "test-bucket",
            "TRACKING_TABLE": "test-table",
        },
    )
    @patch("app.entityresolution")
    @patch("app.assume_cross_account_role")
    @patch("app.dynamodb")
    def test_lambda_handler_completed(
        self, mock_dynamodb, mock_assume_role, mock_entityresolution
    ):
        """Test processing completed job"""
        # Setup mocks
        mock_table = MagicMock()
        mock_dynamodb.Table.return_value = mock_table

        # Mock the get_matching_job response
        mock_entityresolution.get_matching_job.return_value = {"jobStatus": "COMPLETED"}

        # Mock the S3 client
        mock_session = MagicMock()
        mock_s3 = MagicMock()
        mock_session.client.return_value = mock_s3
        mock_assume_role.return_value = mock_session

        # Mock the S3 objects list
        mock_s3.list_objects_v2.return_value = {
            "Contents": [{"Key": "output/test-execution-id/results.csv"}]
        }

        # Mock the S3 object get
        csv_content = "SourceId,MatchId\nrecord1,match1\nrecord2,match2\n"
        mock_s3.get_object.return_value = {
            "Body": io.BytesIO(csv_content.encode("utf-8"))
        }

        # Mock DynamoDB get_item response
        mock_table.get_item.return_value = {
            "Item": {"RecordId": "record1", "MatchId": "old-match1"}
        }

        # Test event
        event = {
            "output_location": "s3://test-bucket/output/test-execution-id",
            "job_id": "test-job-id",
            "execution_id": "test-execution-id",
        }

        # Call the Lambda handler
        result = app.lambda_handler(event, {})

        # Verify expectations
        mock_entityresolution.get_matching_job.assert_called_once_with(
            jobId="test-job-id"
        )
        mock_assume_role.assert_called_once()
        mock_s3.list_objects_v2.assert_called_once()
        mock_s3.get_object.assert_called_once()

        # Should have updated items in DynamoDB for each record
        self.assertEqual(mock_table.update_item.call_count, 2)

        # Verify the response
        self.assertEqual(result["job_id"], "test-job-id")
        self.assertEqual(result["job_status"], "COMPLETED")
        self.assertEqual(result["execution_id"], "test-execution-id")
        self.assertEqual(result["records_processed"], 2)

    @patch.dict(
        os.environ,
        {
            "CROSS_ACCOUNT_ROLE_ARN": "arn:aws:iam::123456789012:role/test-role",
            "CROSS_ACCOUNT_BUCKET": "test-bucket",
            "TRACKING_TABLE": "test-table",
        },
    )
    @patch("app.entityresolution")
    def test_lambda_handler_in_progress(self, mock_entityresolution):
        """Test handling of job still in progress"""
        # Mock the get_matching_job response
        mock_entityresolution.get_matching_job.return_value = {
            "jobStatus": "IN_PROGRESS"
        }

        # Test event
        event = {
            "output_location": "s3://test-bucket/output/test-execution-id",
            "job_id": "test-job-id",
            "execution_id": "test-execution-id",
        }

        # Call the Lambda handler
        result = app.lambda_handler(event, {})

        # Verify expectations
        mock_entityresolution.get_matching_job.assert_called_once_with(
            jobId="test-job-id"
        )

        # Verify the response
        self.assertEqual(result["job_id"], "test-job-id")
        self.assertEqual(result["job_status"], "IN_PROGRESS")
        self.assertEqual(result["execution_id"], "test-execution-id")

    @patch.dict(
        os.environ,
        {
            "CROSS_ACCOUNT_ROLE_ARN": "arn:aws:iam::123456789012:role/test-role",
            "CROSS_ACCOUNT_BUCKET": "test-bucket",
            "TRACKING_TABLE": "test-table",
        },
    )
    @patch("app.entityresolution")
    def test_lambda_handler_missing_params(self, mock_entityresolution):
        """Test error handling with missing parameters"""
        # Test event with missing job_id
        event = {
            "output_location": "s3://test-bucket/output/test-execution-id",
            "execution_id": "test-execution-id",
        }

        # Call the Lambda handler and expect an exception
        with self.assertRaises(ValueError) as context:
            app.lambda_handler(event, {})

        # Verify the exception
        self.assertIn("Missing required parameters", str(context.exception))


if __name__ == "__main__":
    unittest.main()
