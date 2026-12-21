variable "project_id" {
  description = "GCP-projektin tunniste (Project ID)."
  type        = string
}

variable "region" {
  description = "Alue. Data pysyy EU:ssa (ADR-012)."
  type        = string
  default     = "europe-north1"
}

variable "image_tag" {
  description = <<-EOT
    Konttikuvien tunniste, jolla palvelu ja migraatiojob luodaan ensimmäisellä kerralla.
    Myöhemmät julkaisut vaihtavat kuvat gcloudilla, joten muutos tähän ei julkaise uutta versiota.
  EOT
  type        = string
}

variable "db_tier" {
  description = "Cloud SQL -koneen koko. db-f1-micro on jaettu ydin ilman SLA:ta (ADR-012)."
  type        = string
  default     = "db-f1-micro"
}

variable "deletion_protection" {
  description = "Estää tietokannan poiston. Aseta false vain ympäristön purkuun."
  type        = bool
  default     = true
}

variable "deployer_service_account" {
  description = "Julkaisun palvelutilin sähköpostiosoite (GCP_DEPLOYER_SA). Allekirjoittaa savutestin tunnuksen."
  type        = string
}
