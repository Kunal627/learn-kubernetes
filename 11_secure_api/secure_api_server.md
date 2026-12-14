t/test-svc-acc
# Service Accounts and API Authentication

This short exercise follows a service account from creation to pod assignment. It also demonstrates requesting a token for that identity. A service account identifies a workload to the Kubernetes API; authorization is controlled separately by RBAC bindings.

The pod example uses the `my-flask-2:1.0` image. Ensure it is available to your cluster before running the pod step.

## 1. Create and inspect a service account

Create `test-svc-acc` in the current namespace (`default`). The output confirms that Kubernetes created the object.

```sh
kubectl create serviceaccount test-svc-acc
serviceaccount/test-svc-acc created
```

The source text for the next command is split across two lines as shown below. It is preserved verbatim here; review it before running if your intent is to execute a single `kubectl describe` command.

```text
kubectl describe  serviceaccoun
t/test-svc-acc
Name:                test-svc-acc
Namespace:           default
Labels:              <none>
Annotations:         <none>
Image pull secrets:  <none>
Mountable secrets:   <none>
```

## 2. Request a service account token

Request a token associated with the service account. Treat the returned token as a credential: do not paste it into tickets, logs, or source control.

```sh
kubectl create token test-svc-acc
```

## 3. Assign the service account to a pod

Create a pod and set its `serviceAccountName` explicitly. This assigns the workload identity but does not, by itself, grant additional API permissions.

```sh
kubectl run test-pod \
  --image=my-flask-2:1.0 \
  --overrides='{"spec":{"serviceAccountName":"test-svc-acc"}}'
```

Verify which service account is configured on the pod.

```sh
kubectl get pod test-pod -o jsonpath='{.spec.serviceAccountName}'
```
