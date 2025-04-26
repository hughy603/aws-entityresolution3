import os
import sys
import unittest
from unittest.mock import MagicMock, patch

# Add source directory to path
sys.path.append(
    os.path.join(os.path.dirname(__file__), "../../src/initiate_resolution")
)

# Import the Lambda handler
import app


class TestInitiateResolution(unittest.TestCase):
    """Unit tests for the initiate_resolution Lambda function"""

    @patch.dict(
        os.environ,
        {
            "WORKFLOW_NAME": "test-workflow",
            "CROSS_ACCOUNT_ROLE_ARN": "arn:aws:iam::123456789012:role/test-role",
            "CROSS_ACCOUNT_BUCKET": "test-bucket",
            "TRACKING_TABLE": "test-table",
        },
    )
    @patch("app.entityresolution")
    @patch("app.assume_cross_account_role")
    @patch("app.dynamodb")
    def test_lambda_handler_success(
        self, mock_dynamodb, mock_assume_role, mock_entityresolution
    ):
        """Test successful execution of the Lambda handler"""
        # Setup mocks
        mock_table = MagicMock()
        mock_dynamodb.Table.return_value = mock_table

        mock_entityresolution.start_matching_job.return_value = {"jobId": "test-job-id"}

        mock_session = MagicMock()
        mock_s3 = MagicMock()
        mock_session.client.return_value = mock_s3
        mock_assume_role.return_value = mock_session

        mock_s3.list_objects_v2.return_value = {
            "Contents": [{"Key": "input/test1.csv"}, {"Key": "input/test2.csv"}]
        }

        # Test event
        event = {
            "input_location": "s3://test-bucket/input/test",
            "execution_id": "test-execution-id",
        }

        # Call the Lambda handler
        result = app.lambda_handler(event, {})

        # Verify expectations
        mock_entityresolution.start_matching_job.assert_called_once()
        mock_assume_role.assert_called_once()
        mock_s3.list_objects_v2.assert_called_once()

        # Should have put items in DynamoDB for each record
        self.assertEqual(mock_table.put_item.call_count, 2)

        # Verify the response
        self.assertEqual(result["job_id"], "test-job-id")
        self.assertEqual(result["job_status"], "STARTED")
        self.assertEqual(
            result["output_location"], "s3://test-bucket/output/test-execution-id"
        )
        self.assertEqual(result["execution_id"], "test-execution-id")

    @patch.dict(
        os.environ,
        {
            "WORKFLOW_NAME": "test-workflow",
            "CROSS_ACCOUNT_ROLE_ARN": "arn:aws:iam::123456789012:role/test-role",
            "CROSS_ACCOUNT_BUCKET": "test-bucket",
            "TRACKING_TABLE": "test-table",
        },
    )
    @patch("app.entityresolution")
    def test_lambda_handler_error(self, mock_entityresolution):
        """Test error handling in the Lambda handler"""
        # Setup mocks
        mock_entityresolution.start_matching_job.side_effect = Exception("Test error")

        # Test event
        event = {
            "input_location": "s3://test-bucket/input/test",
            "execution_id": "test-execution-id",
        }

        # Call the Lambda handler and expect an exception
        with self.assertRaises(Exception) as context:
            app.lambda_handler(event, {})

        # Verify the exception
        self.assertEqual(str(context.exception), "Test error")


if __name__ == "__main__":
    unittest.main()
