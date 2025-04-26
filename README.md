# AWS Entity Resolution Customer 360 Application

This application implements AWS Entity Resolution for a Customer 360 use case using ML Rules. It processes input data from multiple applications and performs entity resolution to match customer records across different sources.

## Architecture

```mermaid
graph TD
    A[Input Data] -->|Loaded to| B[S3 Bucket in Data Account]
    B -->|Read by| C[Entity Resolution Workflow]
    C -->|Uses| D[Entity Resolution Service]
    D -->|Performs ML Matching| E[ML Match Workflow]
    E -->|Writes Results to| F[S3 Output Location]
    F -->|Processed by| G[Process Results Lambda]
    G -->|Updates| H[DynamoDB Tracking Table]
    I[Step Functions] -->|Orchestrates| C
    I -->|Orchestrates| G

    subgraph "Cross Account"
        B
        F
    end

    subgraph "Application Account"
        C
        D
        E
        G
        H
        I
    end
```

## Key Features

- Uses AWS Entity Resolution service to identify and match customer records
- Implements ML-based matching using rule-based configuration
- Tracks current and previous match IDs for every record
- Supports temporary storage in cross-account S3 buckets
- Uses pre-created KMS key for encryption
- Deployed across DEV, QAT, and PRD environments using GitHub Actions
- All resources tagged with Environment and Billing tags for cost tracking

## Project Structure

```
aws-entity-resolution-app/
├── template/
│   └── template.yaml       # SAM CloudFormation template
├── src/
│   ├── version.py          # Version information
│   ├── initiate_resolution/
│   │   └── app.py          # Lambda to initiate entity resolution
│   ├── process_results/
│   │   └── app.py          # Lambda to process resolution results
│   └── state_machine/
│       └── entity_resolution_workflow.asl.json  # Step Functions definition
├── scripts/
│   └── sync_cf_version.py  # CloudFormation version sync script
├── tests/
│   └── unit/
│       ├── test_initiate_resolution.py
│       └── test_process_results.py
├── .github/
│   └── workflows/
│       ├── release.yml     # Semantic release workflow
│       └── pipeline.yml    # GitHub Actions CI/CD pipeline
├── VERSION.md              # Versioning guidelines
├── pyproject.toml          # Python project config and dependencies
├── .pre-commit-config.yaml # Pre-commit hooks configuration
└── README.md
```

## Version Management

This project follows [Semantic Versioning](https://semver.org/) for both the Python package and CloudFormation infrastructure.

### Automated Versioning

Versioning is fully automated using:

- **Poetry Dynamic Versioning**: Derives versions from git tags
- **Python Semantic Release**: Analyzes commit messages to determine version bumps
- **Conventional Commits**: Enforced via pre-commit hooks
- **GitHub Actions**: Automated releases on push to main

### How It Works

1. Developers write commit messages following the [Conventional Commits](https://www.conventionalcommits.org/) standard:

   - `fix:` → PATCH release
   - `feat:` → MINOR release
   - `feat!:` or `fix!:` or footer with `BREAKING CHANGE:` → MAJOR release

1. When PR is merged to main, GitHub Actions:

   - Runs tests
   - Analyzes commits since last release
   - Determines appropriate version bump
   - Updates CHANGELOG.md
   - Creates a git tag
   - Syncs CloudFormation template version

### Command Reference

```bash
# Create a commit following conventional commit style (enforced)
git commit -m "feat: add new feature"

# View commit history that would trigger a release
semantic-release changelog

# Manually trigger a version bump (not typically needed)
semantic-release version
```

### CloudFormation Deployments

CloudFormation template automatically includes the same version as the Python package, enabling version tracking between deployed infrastructure and code.

## Deployment

The application is deployed using AWS SAM and GitHub Actions pipelines:

1. Changes to the `develop` branch trigger deployment to the DEV environment
1. Changes to the `main` branch trigger deployment to the QAT environment
1. Manual workflow dispatch with the `prd` environment triggers PRD deployment

### Required Parameters

- `Environment`: SDLC environment (dev, qat, prd)
- `ApplicationId`: Application identifier for billing
- `EntityResolutionKmsKeyArn`: ARN of the pre-created KMS key for Entity Resolution
- `CrossAccountBucketArn`: ARN of the S3 bucket in the data account
- `CrossAccountBucketName`: Name of the S3 bucket in the data account
- `CrossAccountRoleArn`: ARN of the role to assume in the data account

## Local Development

### Prerequisites

- Python 3.11+
- AWS SAM CLI
- Poetry 2.x
- AWS credentials configured

### Setup

```bash
# Clone the repository
git clone <repository-url>
cd aws-entity-resolution-app

# Install dependencies with Poetry
poetry install

# Activate the virtual environment
poetry shell

# Run tests
poetry run pytest

# Run pre-commit hooks
poetry run pre-commit run --all-files
```

### Project Configuration

This project uses Poetry 2.0's support for the PEP 621 standard `project` section in pyproject.toml. Dependencies are defined in both the standard `project.dependencies` section and Poetry-specific sections as needed.

Key features of our Poetry 2.0 setup:

- Standard PEP 621 metadata in the `project` section
- Development dependencies in `project.optional-dependencies.dev`
- Package structure defined in `tool.poetry.packages`
- Consistent formatting with Black and isort

## CI/CD Pipeline

The GitHub Actions workflow includes:

1. Unit testing and code linting
1. Building the SAM application
1. Deploying to the appropriate environment
1. Tagging all resources for cost tracking

## Security Considerations

- Uses pre-created KMS key for encryption
- Cross-account access is restricted via IAM roles
- All data in transit and at rest is encrypted
- Temporary storage locations for input and output data
