kubectl apply -f default-pod.yaml 

kubectl exec flask-demo -- id
uid=0(root) gid=0(root) groups=0(root)

kubectl exec flask-demo-non-root -- id


kubectl exec flask-demo -- ls /dev
kubectl exec flask-demo-privileged -- ls /dev


kubectl exec -it flask-demo-change-time -- date +%T -s "01:00:00"
01:00:00
