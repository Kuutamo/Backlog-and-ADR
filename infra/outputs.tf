output "service_url" {
  description = "Testiympäristön osoite (kirjautuminen IAP:llä)."
  value       = google_cloud_run_v2_service.app.uri
}

output "registry" {
  description = "Konttikuvien rekisteri."
  value       = local.registry
}

output "smoke_service_account" {
  description = "Savutestin palvelutili, jonka nimissä julkaisu kutsuu palvelua IAP:n läpi (D-11)."
  value       = google_service_account.smoke.email
}
