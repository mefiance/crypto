terraform {
  required_providers {
    helm = {
      source  = "hashicorp/helm"
      version = "~> 2.17"
    }
  }
}

provider "helm" {
  kubernetes  {
    config_path = "~/.kube/config"
  }
}

resource "helm_release" "crypto" {
  name             = "crypto"
  chart            = "../charts/crypto"
  namespace        = var.namespace
  create_namespace = true

  set {
    name  = "backend_replicas"
    value = var.backend_replicas
  }

  set {
    name = "frontend_replicas"
    value = var.frontend_replicas
  }
  set_sensitive {
    name  = "postgres_password"
    value = var.postgres_password
  }
}
