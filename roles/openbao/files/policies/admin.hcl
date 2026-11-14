# OpenBao full admin policy
path "*" {
  capabilities = ["create", "read", "update", "patch", "delete", "list", "sudo"]
}
