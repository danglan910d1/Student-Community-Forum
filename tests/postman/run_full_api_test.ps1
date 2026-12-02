# Runs the full API test suite with Newman in two passes:
#   pass 1 = folders f00 (setup) + f01 (auth, sends OTP to users D and E)
#   then the OTPs are read from Redis and written into the exported environment
#   pass 2 = folders f02 .. f11
# Usage (from this folder):  powershell -ExecutionPolicy Bypass -File .\run_full_api_test.ps1
param(
    [string]$RedisContainer = "apitest_redis",
    [string]$EnvFile = "Student_Forum_Test.postman_environment.json"
)
Set-Location $PSScriptRoot
$col = "Student_Forum_Full_API.postman_collection.json"
New-Item -ItemType Directory -Force reports | Out-Null

if (-not (docker ps -q --filter "name=^apitest_backend$")) {
    Write-Host "Test stack is not running. Run first: powershell -ExecutionPolicy Bypass -File .\setup_test_env.ps1"
    exit 1
}
# Clear rate-limit counters, lockouts and OTPs left by a previous run (isolated test Redis only),
# otherwise a second run within 5 minutes hits 429 on POST /comments.
docker exec $RedisContainer redis-cli FLUSHALL | Out-Null

newman run $col -e $EnvFile --folder f00 --folder f01 `
    --export-environment reports/env_pass1.json `
    -r "cli,json,htmlextra" --reporter-json-export reports/pass1.json `
    --reporter-htmlextra-export reports/pass1.html --reporter-htmlextra-title "Pass 1 - Setup va Auth"

# Copy the two OTPs from Redis (key otp:reset-password:<userId>) into the environment
$envJson = Get-Content reports/env_pass1.json -Raw -Encoding UTF8 | ConvertFrom-Json
foreach ($u in "D", "E") {
    $id = ($envJson.values | Where-Object { $_.key -eq "ID_$u" }).value
    $otp = (docker exec $RedisContainer redis-cli GET "otp:reset-password:$id").Trim()
    ($envJson.values | Where-Object { $_.key -eq "OTP_$u" }).value = $otp
}
# UTF-8 without BOM, so Newman can parse it
[IO.File]::WriteAllText("$PSScriptRoot\reports\env_pass2.json", ($envJson | ConvertTo-Json -Depth 10), (New-Object Text.UTF8Encoding $false))

newman run $col -e reports/env_pass2.json `
    --folder f02 --folder f03 --folder f04 --folder f05 --folder f06 `
    --folder f07 --folder f08 --folder f09 --folder f10 --folder f11 `
    --working-dir $PSScriptRoot `
    -r "cli,json,htmlextra" --reporter-json-export reports/pass2.json `
    --reporter-htmlextra-export reports/pass2.html --reporter-htmlextra-title "Pass 2 - Toan bo API"
