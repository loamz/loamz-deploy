# Break-glass policy: read bucket credential only, audited
path "secret/data/loamz-data/bucket" {
  capabilities = ["read"]
}
