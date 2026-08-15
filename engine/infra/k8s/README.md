# Kubernetes deployment

The local Docker stack is intentionally not copied into Kubernetes manifests.
For production, deploy Milvus with its official Helm chart and Neo4j with its
supported Kubernetes deployment pattern. Configure network policies, TLS,
managed secrets, persistent-volume backups, pod disruption budgets, resource
limits, and separate namespaces before enabling remote access.

Do not expose ports 19530 or 7687 directly to the public internet.

