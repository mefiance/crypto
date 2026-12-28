output "release_status" {
  value = helm_release.crypto.status
}

output "release_namespace" {
  value = helm_release.crypto.create_namespace
}
