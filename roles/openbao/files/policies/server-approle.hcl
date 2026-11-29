# Data server AppRole policy: access data bucket credentials, directory secrets, metrics token, dns token
path "secret/data/loamz-data/*" {
  capabilities = ["create", "read", "update", "delete", "list"]
}

# Webhook addresses, kept per workspace (webhooks/<workspace id>/<name>): the server only reads them.
path "secret/data/webhooks/*" {
  capabilities = ["read"]
}

# External database connection passwords, kept per workspace (connections/<workspace id>/<name>).
path "secret/data/connections/*" {
  capabilities = ["create", "read", "update", "delete", "list"]
}

path "secret/metadata/connections/*" {
  capabilities = ["read", "delete", "list"]
}

path "secret/metadata/loamz-data/*" {
  capabilities = ["read", "list"]
}
