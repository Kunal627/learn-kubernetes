# RBAC Lab: Service Accounts, Roles, and ClusterRoles

This lab demonstrates how Kubernetes RBAC evaluates a request using a service account, a set of allowed verbs, and the namespace where the request is made. It first grants a service account limited access in one namespace, then inspects a reusable ClusterRole and checks its effect before it is bound to an identity.

The pod examples use the `my-flask-2:1.0` image. Make sure that image is available to the cluster before starting.

## 1. Create the namespace and service accounts

Create a namespace for the monitoring identity. The application identity stays in `default`; the monitoring identity belongs to `rbac-lab`. Service account names are namespace-scoped.

```sh
kubectl create namespace rbac-lab
```

```sh
kubectl create serviceaccount app-sa -n default
```

```sh
kubectl create serviceaccount monitor-sa -n rbac-lab
```

List service accounts to verify both identities and their namespaces.

```sh
kubectl get serviceaccounts -A
```

## 2. Run pods with those identities

Create one pod in each namespace and explicitly set its service account. This illustrates identity assignment to a pod; it does not yet grant either account permission to read or change API resources.

```sh
kubectl run app-pod \
  --image=my-flask-2:1.0 \
  --overrides='{"spec":{"serviceAccountName":"app-sa"}}' \
  -n default
```

```sh
kubectl run monitor-pod \
  --image=my-flask-2:1.0 \
  --overrides='{"spec":{"serviceAccountName":"monitor-sa"}}' \
  -n rbac-lab
```

Check that both pods were created.

```sh
kubectl get pods -A
```

Inspect the application pod's configured service account, then inspect the service account files mounted into the container. Those files provide pod credentials for communicating with the Kubernetes API; RBAC determines what those credentials can do.

```sh
kubectl get pod app-pod -n default \
  -o jsonpath='{.spec.serviceAccountName}'
```

```sh
kubectl exec app-pod -n default -- \
  ls /var/run/secrets/kubernetes.io/serviceaccount/
```

## 3. Define a namespaced Role

Inspect the `pod-reader` Role before applying it. If it does not exist yet, this inspection will report that; the manifest creates it in `default` and allows only `get` and `list` on pods.

```sh
kubectl describe role pod-reader -n default
```

Apply the Role and inspect the resulting rules.

```sh
kubectl apply -f 01-role.yaml
```

```sh
kubectl describe role pod-reader -n default
```

## 4. Bind the Role and test effective permissions

The RoleBinding connects `pod-reader` to `app-sa` in `default`. A RoleBinding grants permissions only in its own namespace, even if the same service account is checked elsewhere.

```sh
kubectl apply -f 02-rolebinding.yaml 
```

Check the allowed action, an action not included in the Role, and the namespace boundary. The expected results are `yes`, `no`, and `no`, respectively.

```sh
kubectl auth can-i list pods --as=system:serviceaccount:default:app-sa -n default
```

```sh
kubectl auth can-i delete pods \
  --as=system:serviceaccount:default:app-sa \
  -n default
```

```sh
kubectl auth can-i list pods \
  --as=system:serviceaccount:default:app-sa \
  -n rbac-lab
```

## 5. Inspect a reusable ClusterRole

Apply the ClusterRole definition and inspect its rules. A ClusterRole can describe permissions reusable across namespaces, but creating it does not grant those permissions to any subject; a binding is still required.

```sh
kubectl apply -f 03-clusterrole.yaml
```

```sh
kubectl describe clusterrole reusable-pod-reader
```

The following checks use `monitor-sa`. In the current sequence, the ClusterRole has not been bound to that service account, so all three checks are expected to return `no`. The folder also contains `04-clusterrole-rolebinding.yaml` for exploring a namespaced RoleBinding to this ClusterRole; that manifest is not applied by the commands in this sequence.

```sh
kubectl auth can-i list pods \
  --as=system:serviceaccount:rbac-lab:monitor-sa \
  -n rbac-lab
```

```sh
kubectl auth can-i list pods \
  --as=system:serviceaccount:rbac-lab:monitor-sa \
  -n default
```

```sh
kubectl auth can-i delete pods \
  --as=system:serviceaccount:rbac-lab:monitor-sa \
  -n rbac-lab
```