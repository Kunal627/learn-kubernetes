# Kubernetes Optimistic Locking

Kubernetes uses **optimistic concurrency control** to prevent two clients from overwriting different changes to the same object. It does not hold a long-lived lock while the object is being edited.

Instead, every Kubernetes object has a `metadata.resourceVersion`. The API server compares this version with the object currently stored in etcd before accepting an update.

## Example: Deployment with a stale manifest

### 1. Create a Deployment

```bash
kubectl create deployment test-lock --image=my-flask-2:1.0 --replicas=3
```

### 2. Save a copy of the Deployment

The saved manifest contains the object's current `resourceVersion`:

```bash
kubectl get deployment test-lock -o yaml > stale_deployment.yaml
```

In this example, the saved `resourceVersion` was `175441`:

```yaml
metadata:
  name: test-lock
  resourceVersion: "175441"
```

You can also inspect the version directly:

```bash
kubectl get deployment test-lock \
  -o jsonpath='{.metadata.resourceVersion}'
```

### 3. Update the live object from another client

Scale the Deployment to five replicas:

```bash
kubectl scale deployment test-lock --replicas=5
```

This changes the live object and creates a new `resourceVersion`. The earlier copy in `stale_deployment.yaml` still contains version `175441`.

### 4. Attempt to replace the stale object

```bash
kubectl replace -f stale_deployment.yaml
```

The API server rejects the operation:

```text
Error from server (Conflict): error when replacing "stale_deployment.yaml":
Operation cannot be fulfilled on deployments.apps "test-lock":
The object has been modified; please apply your changes to the latest version
and try again.
```

## Why the update fails

The sequence is:

1. Client A reads the Deployment with `resourceVersion: 175441`.
2. Client B scales the Deployment to five replicas.
3. The API server stores the scale change and assigns a new `resourceVersion`.
4. Client A sends a replacement using the old `resourceVersion: 175441`.
5. The API server detects that the supplied version is stale and returns HTTP `409 Conflict`.

```text
Saved manifest:  175441 ─┐
                         ├─ mismatch ─► Conflict
Live object:     175xxx ─┘
```

This behavior prevents lost updates. Without a resource-version check, Client A could replace the live five-replica configuration with an older three-replica configuration.

## Optimistic locking versus pessimistic locking

| Optimistic locking | Pessimistic locking |
|---|---|
| Allows concurrent reads and changes | Restricts access with a lock |
| Detects conflicts at write time | Prevents other writers before changes begin |
| Requires retry after a conflict | Releases the lock after the operation completes |
| Used by the Kubernetes API server | Not how Kubernetes object updates normally work |

## Resolve a conflict

Fetch the latest object and include its current `resourceVersion` before making the change:

```bash
kubectl get deployment test-lock -o yaml > latest_deployment.yaml
```

For this example, verify that it now contains the expected replica count:

```bash
kubectl get deployment test-lock -o jsonpath='{.spec.replicas}{"\n"}'
```

Then either edit the latest file and apply it:

```bash
kubectl replace -f latest_deployment.yaml
```

or make an intended change directly:

```bash
kubectl scale deployment test-lock --replicas=3
```

## Declarative alternative: Server-side apply

For repeated declarative changes, use `kubectl apply` and keep only the fields managed by the local manifest:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: test-lock
spec:
  replicas: 3
  selector:
    matchLabels:
      app: test-lock
  template:
    metadata:
      labels:
        app: test-lock
    spec:
      containers:
        - name: my-flask-2
          image: my-flask-2:1.0
```

```bash
kubectl apply -f deployment.yaml
```

Server-side apply still uses Kubernetes resource ownership and conflict detection when fields are changed concurrently.

## What if both administrators use minimal manifests?

Suppose Admin A and Admin B both submit manifests that contain only user-defined fields and omit server-managed fields such as `resourceVersion`, `uid`, and `status`:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: test-lock
spec:
  replicas: 5
```

These fields describe the desired configuration, but they do not contain a snapshot of the object's most recently stored server state.

### Using `kubectl replace`

A replace operation normally requires `metadata.resourceVersion` so the API server can verify that the object has not changed since it was read.

```bash
kubectl replace -f admin-a.yaml
```

If the manifest does not contain the live object's resource version, Kubernetes cannot perform the optimistic-concurrency check as an update from a stale snapshot. The request is normally rejected as invalid or an update conflict, depending on how the client populates the resource version.

To replace an existing object safely, retrieve the latest object first:

```bash
kubectl get deployment test-lock -o yaml > latest.yaml
```

Edit only the fields you intend to change in `latest.yaml`, such as `spec.replicas`, and replace it:

```bash
kubectl replace -f latest.yaml
```

If another administrator changes the object after the latest manifest is fetched, the replace request is rejected with `409 Conflict`.

### Using `kubectl apply`

`kubectl apply` works differently. It does not require a user to copy `resourceVersion` into the manifest. The client reads or reconstructs the live and previously applied state, creates a patch containing the differences, and sends that patch to the API server.

For example:

```bash
kubectl apply -f admin-a.yaml
kubectl apply -f admin-b.yaml
```

This can prevent a full stale object from overwriting the entire live object. However, it does not guarantee that two administrators will see the same final result:

- The patch for changing `spec.replicas` to `5` is applied.
- The patch for changing `spec.replicas` to `7` is applied afterward and becomes the final replica count.
- Two patches that change different fields can both be valid.
- Conflicting changes to the same field follow patch semantics or conflict rules; server-side apply may reject the request when `force` is not used.

Because a minimal manifest does not include `resourceVersion`, it cannot by itself prove which live snapshot an administrator was editing. Kubernetes applies the latest operation as a patch or detects a managed-field conflict, rather than restoring an entire stale copy of the object.

### Client-side apply versus server-side apply

| Method | Behavior for a minimal manifest |
|---|---|
| `kubectl replace` | Requires a current `resourceVersion`; otherwise update validation or conflict detection may reject it |
| `kubectl apply` (client-side behavior) | Computes a patch from desired, previous, and live state |
| Server-side apply | Tracks field ownership and can detect conflicts when two controllers or administrators manage the same field |

## Scenario summary

For a truly stale manifest, optimistic locking protects the object by comparing the submitted `resourceVersion` with the live version.

For a minimal manifest:

1. The server-managed `resourceVersion` is absent.
2. `kubectl replace` cannot safely replace the live object from that minimal copy.
3. `kubectl apply` performs a patch instead of replacing the whole object.
4. Independent fields can still be updated independently.
5. The latest operation on the same field wins unless apply conflict rules block it.

Therefore, administrators should share manifests containing only desired fields, but should use `kubectl apply` or server-side apply for routine declarative changes. Fetch a full object and retain its current `resourceVersion` when a full-object `replace` is required.

## Key takeaways

- `metadata.resourceVersion` is Kubernetes' concurrency-control value.
- A write is accepted only if the supplied resource version matches the live object.
- A stale write returns `409 Conflict`.
- Fetch the latest object, merge the desired change, and retry.
- Kubernetes uses optimistic concurrency rather than holding an object lock.