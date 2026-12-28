variable "namespace" {
  type    = string
  default = "crypto"
}

variable "backend_replicas" {
  type    = number
  default = 1
}

variable "frontend_replicas" {
  type    = number
  default = 1
}

variable "postgres_password" {
  type      = string
  sensitive = true
}
