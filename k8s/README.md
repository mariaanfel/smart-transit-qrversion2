## 7. Kubernetes deployment (Minikube)

Run from the repository root.

```bash
minikube start --driver=docker --cpus=2 --memory=4096
minikube addons enable metrics-server
kubectl apply -f k8s/00-namespace.yaml
kubectl create configmap db-init --from-file=01-init.sql=database/init.sql -n smart-transit
cp k8s/templates/secret.example.yaml k8s/secret.yaml   # then change the password
kubectl apply -f k8s/
kubectl get pods -n smart-transit -w
```

Access: `kubectl port-forward -n smart-transit service/frontend 8090:80`, then open http://localhost:8090

| Task | Command |
|---|---|
| Scale | `kubectl scale deployment booking-service --replicas=3 -n smart-transit` |
| Pod recovery | `kubectl delete pod <pod-name> -n smart-transit` |
| Logs | `kubectl logs -l app=validation-service -n smart-transit --prefix --tail=30` |
| Resource usage | `kubectl top pods -n smart-transit` |
| Events | `kubectl get events -n smart-transit --sort-by=.lastTimestamp` |
| Dashboard | `minikube dashboard` |
| Validation counters | http://localhost:8090/api/validation/stats |
| Restart on new images | `kubectl rollout restart deployment -n smart-transit` |
