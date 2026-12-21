# Julkaisun savutesti IAP:n läpi (D-11, ADR-013). Savutestillä on oma palvelutili, jolla on vain
# IAP-pääsy palveluun. Julkaisun palvelutili allekirjoittaa savutestin tunnuksen (JWT) sen nimissä.
resource "google_service_account" "smoke" {
  account_id   = "backlog-smoke"
  display_name = "Backlog ja ADR: julkaisun savutesti IAP:n läpi"
}

resource "google_iap_web_cloud_run_service_iam_member" "smoke" {
  location               = var.region
  cloud_run_service_name = google_cloud_run_v2_service.app.name
  role                   = "roles/iap.httpsResourceAccessor"
  member                 = "serviceAccount:${google_service_account.smoke.email}"
}

# Oikeus vain tähän palvelutiliin, ei koko projektiin (Googlen suositus).
resource "google_service_account_iam_member" "deployer_signs_smoke_token" {
  service_account_id = google_service_account.smoke.name
  role               = "roles/iam.serviceAccountTokenCreator"
  member             = "serviceAccount:${var.deployer_service_account}"
}
