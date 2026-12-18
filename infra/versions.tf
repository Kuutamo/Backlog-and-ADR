# Testiympäristö Google Cloudissa (D-03, ADR-012). Ajetaan OpenTofulla.
terraform {
  required_version = ">= 1.9"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 8.12"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.9"
    }
  }

  # Tila on alustusskriptin luomassa bucketissa. Bucketin nimi annetaan init-vaiheessa:
  # tofu init -backend-config="bucket=<projekti>-tofu-state"
  backend "gcs" {
    prefix = "test"
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}
