# Data server AppRole policy: read data bucket credentials and directory secrets
path "secret/data/loamz-data/*" {
  capabilities = ["read", "list"]
}
