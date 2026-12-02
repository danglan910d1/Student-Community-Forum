# Starts an isolated test stack for the API suite (never touches your real database):
#   apitest_mongo (MongoDB 7, single-node replica set - post approval needs transactions)
#   apitest_redis (Redis 7)
#   apitest_backend (back-end on http://localhost:5055) + one seeded admin
# Admin email/password are taken from the Postman environment file, so the suite can log in.
# Optional: put CLOUDINARY_NAME / CLOUDINARY_KEY / CLOUDINARY_SECRET in cloudinary.env to test image upload.
# Usage (from this folder):  powershell -ExecutionPolicy Bypass -File .\setup_test_env.ps1
param(
    [string]$Image = "forum-apitest-backend",
    [string]$EnvFile = "Student_Forum_Test.postman_environment.json",
    [int]$Port = 5055
)
Set-Location $PSScriptRoot

# Always rebuild from ..\..\back-end so the tests run against the current code (cached layers make it fast)
Write-Host "0/5 Building back-end image '$Image'..."
docker build -q -f Dockerfile.apitest -t $Image ..\..\back-end | Out-Null
if ($LASTEXITCODE -ne 0) { Write-Host "Build failed. Run: docker build -f Dockerfile.apitest -t $Image ..\..\back-end"; exit 1 }

$vars = (Get-Content $EnvFile -Raw -Encoding UTF8 | ConvertFrom-Json).values
$adminEmail = ($vars | Where-Object { $_.key -eq "adminEmail" }).value
$adminPassword = ($vars | Where-Object { $_.key -eq "adminPassword" }).value
$jwt = [guid]::NewGuid().ToString("N") + [guid]::NewGuid().ToString("N")

Write-Host "1/5 Removing old test containers (if any)..."
docker rm -f apitest_backend apitest_mongo apitest_redis *> $null
docker network rm apitest_net *> $null
docker network create apitest_net | Out-Null

Write-Host "2/5 Starting MongoDB (replica set rs0) and Redis..."
docker run -d --name apitest_mongo --network apitest_net mongo:7 --replSet rs0 --bind_ip_all | Out-Null
docker run -d --name apitest_redis --network apitest_net redis:7-alpine | Out-Null
for ($i = 0; $i -lt 30; $i++) {
    docker exec apitest_mongo mongosh --quiet --eval "db.runCommand({ping:1}).ok" *> $null
    if ($LASTEXITCODE -eq 0) { break }
    Start-Sleep -Seconds 1
}
docker exec apitest_mongo mongosh --quiet --eval "rs.initiate({_id:'rs0',members:[{_id:0,host:'apitest_mongo:27017'}]}).ok" | Out-Null
for ($i = 0; $i -lt 30; $i++) {
    $primary = docker exec apitest_mongo mongosh --quiet --eval "db.hello().isWritablePrimary"
    if ("$primary".Trim() -eq "true") { break }
    Start-Sleep -Seconds 1
}

Write-Host "3/5 Starting back-end on port $Port..."
$cloud = @()
if (Test-Path cloudinary.env) { $cloud = @("--env-file", "$PSScriptRoot\cloudinary.env"); Write-Host "    cloudinary.env found - image upload will be tested" }
docker run -d --name apitest_backend --network apitest_net -p "${Port}:5000" `
    -e PORT=5000 -e NODE_ENV=development `
    -e "MONGO_URI=mongodb://apitest_mongo:27017/forum_apitest?replicaSet=rs0" `
    -e "REDIS_URL=redis://apitest_redis:6379" -e "JWT_SECRET=$jwt" `
    -e "ADMIN_EMAIL=$adminEmail" -e "ADMIN_PASSWORD=$adminPassword" -e "ADMIN_NAME=API Test Admin" `
    -v "$PSScriptRoot\seed_admin.js:/app/seed_admin.js:ro" @cloud $Image | Out-Null

Write-Host "4/5 Waiting for http://localhost:$Port/api ..."
$up = $false
for ($i = 0; $i -lt 40; $i++) {
    try { Invoke-WebRequest "http://localhost:$Port/api/topics" -UseBasicParsing -TimeoutSec 2 | Out-Null; $up = $true; break } catch { Start-Sleep -Seconds 1 }
}
if (-not $up) { Write-Host "Back-end did not start. Check: docker logs apitest_backend"; exit 1 }

Write-Host "5/5 Seeding admin account..."
docker exec apitest_backend node seed_admin.js
Write-Host "Done. Run the tests with: powershell -ExecutionPolicy Bypass -File .\run_full_api_test.ps1"
