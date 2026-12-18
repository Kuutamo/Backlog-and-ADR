# Konttikuvat commitin SHA:lla tunnistettuina. Vanhat kuvat siivotaan automaattisesti.
resource "google_artifact_registry_repository" "images" {
  repository_id = "backlog"
  location      = var.region
  format        = "DOCKER"
  description   = "Backlog ja ADR: backendin ja frontendin kuvat (ADR-011, ADR-012)"

  cleanup_policy_dry_run = false

  cleanup_policies {
    id     = "sailyta-uusimmat"
    action = "KEEP"
    most_recent_versions {
      keep_count = 10
    }
  }

  cleanup_policies {
    id     = "poista-vanhat"
    action = "DELETE"
    condition {
      older_than = "2592000s" # 30 vrk
    }
  }
}
