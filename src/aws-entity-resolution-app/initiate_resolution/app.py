from datetime import datetime
import json
import os
from typing import Any
import uuid

import boto3

# Initialize clients
entityresolution = boto3.client("entityresolution")
dynamodb = boto3.resource("dynamodb")

# Environment variables
WORKFLOW_NAME = os.environ["WORKFLOW_NAME"]
TRACKING_TABLE = os.environ["TRACKING_TABLE"]
INPUT_S3_URI = os.environ["INPUT_S3_URI"]
OUTPUT_S3_URI = os.environ["OUTPUT_S3_URI"]
KMS_KEY_ARN = os.environ["KMS_KEY_ARN"]
ENVIRONMENT = os.environ.get("ENVIRONMENT", "dev")

# Get reference to DynamoDB table
table = dynamodb.Table(TRACKING_TABLE)


def extract_bucket_and_key(s3_uri: str) -> tuple:
    """Extract bucket name and key from S3 URI

    Args:
        s3_uri: The S3 URI (e.g., s3://bucket-name/path/to/object)

    Returns:
        tuple: (bucket_name, key)
    """
    parts = s3_uri.replace("s3://", "").split("/", 1)
    bucket = parts[0]
    key = parts[1] if len(parts) > 1 else ""
    return bucket, key


def lambda_handler(event: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
    """Lambda function to initiate entity resolution workflow

    Args:
        event: The Lambda event
        context: The Lambda context

    Returns:
        Dict[str, Any]: The response containing job details
    """
    print(f"Received event: {json.dumps(event)}")

    # Extract input location from event or use default
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    input_location = event.get("input_location", f"{INPUT_S3_URI}/input/{timestamp}")
    execution_id = event.get("execution_id", str(uuid.uuid4()))

    try:
        # Create output path for Snowflake
        output_location = f"{OUTPUT_S3_URI}/{ENVIRONMENT}/output/{execution_id}"

        # Extract bucket and key for input and output
        input_bucket, input_key = extract_bucket_and_key(input_location)
        output_bucket, output_key = extract_bucket_and_key(output_location)

        # Start the matching workflow
        response = entityresolution.start_matching_job(
            inputSourceConfig={
                "s3SourceConfig": {"bucket": input_bucket, "key": input_key}
            },
            outputSourceConfig={
                "s3OutputConfig": {"bucket": output_bucket, "key": output_key},
                "KMSArn": KMS_KEY_ARN,
            },
            workflowName=WORKFLOW_NAME,
        )

        job_id = response["jobId"]

        # Record job metadata in DynamoDB
        table.put_item(
            Item={
                "RecordId": f"job-{job_id}",
                "JobId": job_id,
                "ExecutionId": execution_id,
                "InputLocation": input_location,
                "OutputLocation": output_location,
                "ProcessingStatus": "IN_PROGRESS",
                "CreatedAt": datetime.now().isoformat(),
            }
        )

        return {
            "job_id": job_id,
            "job_status": "STARTED",
            "output_location": output_location,
            "execution_id": execution_id,
        }

    except Exception as e:
        print(f"Error starting matching job: {e!s}")
        raise e
