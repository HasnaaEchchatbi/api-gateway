# Enregistre les services (a relancer apres chaque redemarrage de la Gateway)
$services = @{
  "auth-service"      = "http://127.0.0.1:8081"
  "catalog-service"   = "http://127.0.0.1:8082"
  "inventory-service" = "http://127.0.0.1:8083"
  "orders-service"    = "http://127.0.0.1:8084"
  "payment-service"   = "http://127.0.0.1:8085"
  "shipping-service"  = "http://127.0.0.1:8086"
  "analytics-service" = "http://127.0.0.1:8088"
}
foreach ($s in $services.GetEnumerator()) {
  $body = @{ name = $s.Key; address = $s.Value } | ConvertTo-Json
  Invoke-RestMethod -Method Post http://localhost:8090/registry/register -ContentType "application/json" -Body $body
}
