# Data server AppRole policy: access data bucket credentials, directory secrets, metrics token, dns token
path "secret/data/loamz-data/*" {
  capabilities = ["create", "read", "update", "delete", "list"]
}

path "secret/metadata/loamz-data/*" {
  capabilities = ["read", "list"]
}
