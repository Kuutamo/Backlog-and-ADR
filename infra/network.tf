# Oma VPC: Cloud Run yltää tietokantaan Direct VPC egressillä, eikä tietokannalla ole
# julkista osoitetta (D-04).
resource "google_compute_network" "main" {
  name                    = "backlog"
  auto_create_subnetworks = false
}

resource "google_compute_subnetwork" "run" {
  name                     = "backlog-run"
  network                  = google_compute_network.main.id
  region                   = var.region
  ip_cidr_range            = "10.10.0.0/24"
  private_ip_google_access = true
}

# Private Services Access: Googlen hallinnoima Cloud SQL saa osoitteen tästä lohkosta.
resource "google_compute_global_address" "private_services" {
  name          = "backlog-private-services"
  purpose       = "VPC_PEERING"
  address_type  = "INTERNAL"
  prefix_length = 20
  network       = google_compute_network.main.id
}

resource "google_service_networking_connection" "private_services" {
  network                 = google_compute_network.main.id
  service                 = "servicenetworking.googleapis.com"
  reserved_peering_ranges = [google_compute_global_address.private_services.name]
}
