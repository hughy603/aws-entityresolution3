import csv
from datetime import datetime
import io
import json
import os

import boto3

# Initialize clients
entityresolution = boto3.client("entityresolution")
dynamodb = boto3.resource("dynamodb")
sts = boto3.client("sts")

# Environment variables
CROSS_ACCOUNT_ROLE_ARN = os.environ["CROSS_ACCOUNT_ROLE_ARN"]
CROSS_ACCOUNT_BUCKET = os.environ["CROSS_ACCOUNT_BUCKET"]
TRACKING_TABLE = os.environ["TRACKING_TABLE"]

# Get reference to DynamoDB table
table = dynamodb.Table(TRACKING_TABLE)


def assume_cross_account_role():
    """Assume the cross-account role to access S3 bucket"""
    response = sts.assume_role(
        RoleArn=CROSS_ACCOUNT_ROLE_ARN, RoleSessionName="EntityResolutionSession"
    )
    credentials = response["Credentials"]

    return boto3.Session(
        aws_access_key_id=credentials["AccessKeyId"],
        aws_secret_access_key=credentials["SecretAccessKey"],
        aws_session_token=credentials["SessionToken"],
    )


def lambda_handler(event, context):
    """Lambda function to process entity resolution results"""
    print(f"Received event: {json.dumps(event)}")

    try:
        # Extract job details from event
        output_location = event.get("output_location")
        job_id = event.get("job_id")
        execution_id = event.get("execution_id")

        if not output_location or not job_id:
            raise ValueError("Missing required parameters: output_location and job_id")

        # Check job status
        response = entityresolution.get_matching_job(jobId=job_id)

        job_status = response["jobStatus"]

        if job_status != "COMPLETED":
            return {
                "job_id": job_id,
                "job_status": job_status,
                "execution_id": execution_id,
            }

        # Process the results
        cross_account_session = assume_cross_account_role()
        s3 = cross_account_session.client("s3")

        # Get the output files
        output_prefix = output_location.replace(f"s3://{CROSS_ACCOUNT_BUCKET}/", "")
        response = s3.list_objects_v2(Bucket=CROSS_ACCOUNT_BUCKET, Prefix=output_prefix)

        match_data = {}

        # Process each output file (in a real implementation, you'd need to handle larger files)
        for obj in response.get("Contents", []):
            if obj["Key"].endswith(".csv"):
                s3_object = s3.get_object(Bucket=CROSS_ACCOUNT_BUCKET, Key=obj["Key"])

                content = s3_object["Body"].read().decode("utf-8")
                csv_reader = csv.DictReader(io.StringIO(content))

                # Process each row in the output CSV
                for row in csv_reader:
                    # Extract the match data
                    record_id = row.get(
                        "SourceId"
                    )  # Adjust field name based on actual output
                    match_id = row.get(
                        "MatchId"
                    )  # Adjust field name based on actual output

                    if record_id and match_id:
                        match_data[record_id] = match_id

        # Update DynamoDB with match results
        for record_id, match_id in match_data.items():
            # Get the previous match ID if it exists
            response = table.get_item(Key={"RecordId": record_id})

            previous_match_id = None
            if "Item" in response:
                previous_match_id = response["Item"].get("MatchId")

            # Update with new match ID
            table.update_item(
                Key={"RecordId": record_id},
                UpdateExpression="set MatchId = :m, PreviousMatchId = :pm, ProcessingStatus = :s, UpdatedAt = :u",
                ExpressionAttributeValues={
                    ":m": match_id,
                    ":pm": previous_match_id,
                    ":s": "COMPLETED",
                    ":u": datetime.now().isoformat(),
                },
            )

        # Clean up temporary input/output files if needed
        # In a real implementation, you might want to move them to an archive location

        return {
            "job_id": job_id,
            "job_status": "COMPLETED",
            "execution_id": execution_id,
            "records_processed": len(match_data),
        }

    except Exception as e:
        print(f"Error processing matching job results: {e!s}")
        raise e
