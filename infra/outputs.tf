output "service_url" {
  description = "Testiympäristön osoite (kirjautuminen IAP:llä)."
  value       = google_cloud_run_v2_service.app.uri
}

output "registry" {
  description = "Konttikuvien rekisteri."
  value       = local.registry
}
