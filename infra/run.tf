locals {
  registry  = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.images.repository_id}"
  api_image = "${local.registry}/api:${var.image_tag}"
  web_image = "${local.registry}/web:${var.image_tag}"
}

data "google_project" "this" {}

# Sovelluksen oma palvelutili: lukee vain tietokannan yhteysosoitteen.
resource "google_service_account" "app" {
  account_id   = "backlog-app"
  display_name = "Backlog ja ADR: Cloud Run -palvelu ja migraatiot"
}

resource "google_secret_manager_secret_iam_member" "app_database_url" {
  secret_id = google_secret_manager_secret.database_url.id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.app.email}"
}

# Yksi Cloud Run -palvelu, jossa frontend ottaa liikenteen vastaan ja backend on sivukonttina
# samassa instanssissa (ADR-012). Kirjautuminen IAP:llä suoraan palvelussa.
resource "google_cloud_run_v2_service" "app" {
  name        = "backlog-test"
  location    = var.region
  ingress     = "INGRESS_TRAFFIC_ALL"
  iap_enabled = true
  # Palvelussa ei ole dataa, ja se luodaan koodista uudelleen, joten poistosuojaa ei tarvita.
  # Suoja estäisi myös keskeytyneen luonnin jälkeisen uudelleenluonnin.
  deletion_protection = false

  template {
    service_account                  = google_service_account.app.email
    max_instance_request_concurrency = 80

    scaling {
      min_instance_count = 0
      max_instance_count = 2
    }

    vpc_access {
      egress = "PRIVATE_RANGES_ONLY"
      network_interfaces {
        network    = google_compute_network.main.id
        subnetwork = google_compute_subnetwork.run.id
      }
    }

    containers {
      name       = "web"
      image      = local.web_image
      depends_on = ["api"]

      ports {
        container_port = 8080
      }
      env {
        name  = "API_URL"
        value = "http://localhost:8000"
      }
      resources {
        limits = {
          cpu    = "1"
          memory = "256Mi"
        }
        cpu_idle = true
      }
    }

    # Backend kuuntelee kuvan oletusporttia 8000: Cloud Run antaa PORT-muuttujan vain
    # liikenteen vastaanottavalle kontille.
    containers {
      name  = "api"
      image = local.api_image

      env {
        name = "DATABASE_URL"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.database_url.secret_id
            version = "latest"
          }
        }
      }
      resources {
        limits = {
          cpu    = "1"
          memory = "512Mi"
        }
        cpu_idle = true
      }
      # /health vastaa 200 vasta, kun tietokantayhteys toimii. Uusi revisio ei ota liikennettä
      # vastaan ennen sitä.
      startup_probe {
        http_get {
          path = "/health"
          port = 8000
        }
        period_seconds    = 3
        timeout_seconds   = 2
        failure_threshold = 20
      }
    }
  }

  # Julkaisut vaihtavat kuvat ja liikenteen gcloudilla (deploy.yml). OpenTofu hallitsee muut
  # asetukset. Liikenne jätetään pois, jottei apply siirrä sitä palautuksen jälkeen takaisin
  # rikkinäiselle revisiolle (D-11).
  lifecycle {
    ignore_changes = [
      template[0].containers[0].image,
      template[0].containers[1].image,
      traffic,
      client,
      client_version,
    ]
  }

  # Cloud Run tarkistaa luonnissa, että salaisuudella on versio, joten se luodaan ensin.
  depends_on = [
    google_secret_manager_secret_iam_member.app_database_url,
    google_secret_manager_secret_version.database_url,
  ]
}

# IAP:n palveluagentti kutsuu palvelua käyttäjän puolesta. Muilla ei ole run.invoker-oikeutta.
# Agentin luo julkaisutyönkulku (gcloud beta services identity create), koska vakaa provider
# ei tue sitä.
resource "google_cloud_run_v2_service_iam_member" "iap_invoker" {
  name     = google_cloud_run_v2_service.app.name
  location = var.region
  role     = "roles/run.invoker"
  member   = "serviceAccount:service-${data.google_project.this.number}@gcp-sa-iap.iam.gserviceaccount.com"
}

# Migraatiot ajetaan backendin kuvalla ennen uuden version käyttöönottoa (ADR-011).
resource "google_cloud_run_v2_job" "migrate" {
  name                = "migrate"
  location            = var.region
  deletion_protection = false # kuten palvelussa: ei dataa, luodaan koodista

  template {
    task_count = 1
    template {
      service_account = google_service_account.app.email
      max_retries     = 0
      timeout         = "300s"

      vpc_access {
        egress = "PRIVATE_RANGES_ONLY"
        network_interfaces {
          network    = google_compute_network.main.id
          subnetwork = google_compute_subnetwork.run.id
        }
      }

      containers {
        image   = local.api_image
        command = ["alembic", "-c", "/app/alembic.ini", "upgrade", "head"]
        env {
          name = "DATABASE_URL"
          value_source {
            secret_key_ref {
              secret  = google_secret_manager_secret.database_url.secret_id
              version = "latest"
            }
          }
        }
      }
    }
  }

  lifecycle {
    ignore_changes = [
      template[0].template[0].containers[0].image,
      client,
      client_version,
    ]
  }

  # Cloud Run tarkistaa luonnissa, että salaisuudella on versio, joten se luodaan ensin.
  depends_on = [
    google_secret_manager_secret_iam_member.app_database_url,
    google_secret_manager_secret_version.database_url,
  ]
}

