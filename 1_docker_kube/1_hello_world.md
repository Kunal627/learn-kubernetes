# Your first Docker and Kubernetes application

In this exercise, you will run a small Flask application first in Docker and then in a local Kubernetes cluster. Docker packages the application in an image; Kubernetes runs containers from that image and keeps the requested number of copies running.

## Before you start

- Install Docker and make sure its daemon is running. Check with `docker version`.
- For the Kubernetes section, install [kind](https://kind.sigs.k8s.io/docs/user/quick-start/#installation) and [kubectl](https://kubernetes.io/docs/tasks/tools/). Check them with `kind version` and `kubectl version --client`.
- Run the commands below from the `1_docker_kube` directory. From the repository root, use:

  ```bash
  cd 1_docker_kube
  ```

## Optional: Run the app locally with Python

A virtual environment keeps this project's Python packages separate from other projects. This section is optional: the Docker image installs its own dependencies.

On Ubuntu or Debian, install Python and its virtual environment tools (requires administrator access):

```bash
sudo apt update
sudo apt install python3 python3-venv python3-pip -y
```

On another operating system, install Python 3 using its usual package manager or the [official Python downloads](https://www.python.org/downloads/). Create and activate the environment, then install the app's dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

The activation command above is for Bash on Linux or macOS; in Windows PowerShell, use `.venv\Scripts\Activate.ps1` instead. Your prompt usually shows `(.venv)` while the environment is active.

Open <http://localhost:5000/> to see the JSON response or <http://localhost:5000/health> to check the health endpoint. Press `Ctrl+C` to stop the server, then run `deactivate` to leave the virtual environment. Activate it again whenever you want to run the app locally. Stop the server before continuing so port 5000 is free.

## 1. Try a container

```bash
docker run --rm busybox echo "Hello world"
```

Docker downloads the `busybox` image if it is not already available locally, creates a container, and runs the command inside it. The output ends with `Hello world`. The `--rm` option removes the container after it exits.

## 2. Build and run the Flask application

Build an image from the `Dockerfile` in the current directory. The tag `my-flask-app:1.0` gives the image a name and version:

```bash
docker build -t my-flask-app:1.0 .
```

Start a container in the background and connect port 5000 on your computer to port 5000 in the container:

```bash
docker run -d --name flask-demo -p 5000:5000 my-flask-app:1.0
```

Open <http://localhost:5000/> to see a JSON response with a message and the container's hostname. The health endpoint is at <http://localhost:5000/health>. You can also inspect the container with `docker ps` or see its output with `docker logs flask-demo`.

When you are finished, stop and remove the container. This also frees port 5000 for the Kubernetes example:

```bash
docker stop flask-demo
docker rm flask-demo
```

## 3. Create a local Kubernetes cluster

[kind](https://kind.sigs.k8s.io/) runs Kubernetes nodes as Docker containers for local testing. Choose **one** of the following options to create a cluster named `test-cluster`.

For a single-node cluster, run:

```bash
kind create cluster --name test-cluster --wait 5m
```

Alternatively, create a three-node cluster with one control-plane node and two worker nodes:

```bash
kind create cluster --name test-cluster --config kind-3nodes.yaml --wait 5m
```

The control plane manages the cluster; workers run application workloads. The `--wait 5m` option waits up to five minutes for the control plane to become ready. Both commands use the same name, so delete the first cluster before creating the other.

Verify the cluster and select its context:

```bash
kind get clusters
kubectl config use-context kind-test-cluster
kubectl cluster-info
kubectl get nodes
```

You should see `test-cluster` and one or three nodes, depending on your choice. Wait for the nodes to show `Ready`. Check the selected cluster at any time with `kubectl config current-context`.

## 4. Run the application on Kubernetes

A kind cluster runs its nodes as Docker containers, so the image built in step 2 must be loaded into those nodes before Kubernetes can use it:

```bash
kind load docker-image my-flask-app:1.0 --name test-cluster
kubectl config use-context kind-test-cluster
kubectl apply -f app_deploy.yaml
kubectl rollout status deployment/flask-demo
kubectl get pods
```

The manifest creates a Deployment named `flask-demo` with two replicas (copies of the application). Wait until the rollout completes and the pods are running. If a pod does not start, inspect it with `kubectl describe pod <pod-name>` and check its logs with `kubectl logs <pod-name>`.

Forward a local port to the Deployment:

```bash
kubectl port-forward deployment/flask-demo 5000:5000
```

Keep this command running and open <http://localhost:5000/> or <http://localhost:5000/health>. Port forwarding selects one pod; its hostname identifies the pod that handled the request. Press `Ctrl+C` in the terminal to stop forwarding.

## 5. Clean up

Remove the Kubernetes resources created by the manifest:

```bash
kubectl delete -f app_deploy.yaml
```

To delete the whole kind cluster when you no longer need it, run the following. This removes all workloads running in the cluster:

```bash
kind delete cluster --name test-cluster
```

If the app cannot start because port 5000 is already in use, stop the other process using it before retrying.
