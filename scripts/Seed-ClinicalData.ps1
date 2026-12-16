param(
    [ValidateRange(1, 100)]
    [int]$Count = 10,

    [switch]$OnlyIfEmpty
)

$ErrorActionPreference = "Stop"
if ($OnlyIfEmpty) {
    $recordCount = docker exec clinicalbridge-postgres `
        psql -U clinicalbridge -d clinicalbridge `
        -t -A -c "SELECT COUNT(*) FROM clinical_messages;"

    if ($LASTEXITCODE -ne 0) {
        throw "Unable to check the ClinicalBridge database."
    }

    $recordCount = [int]$recordCount.Trim()

    if ($recordCount -gt 0) {
        Write-Host "Database already contains $recordCount messages."
        Write-Host "Skipping synthetic data seeding."
        exit 0
    }
}

$endpoint = "http://localhost:5001/api/hl7/adt/a01/send"

$successful = 0
$failed = 0

Write-Host "ClinicalBridge Synthetic Data Seeder"
Write-Host "Generating $Count synthetic ADT messages..."
Write-Host ""

for ($i = 1; $i -le $Count; $i++) {
    try {
        $response = Invoke-RestMethod `
            -Uri $endpoint `
            -Method Post

        $ack = $response.Acknowledgment -split "`r" |
            Where-Object { $_ -like "MSA|*" } |
            Select-Object -First 1

        if ($ack -like "MSA|AA|*") {
            $successful++

            Write-Host "[$i/$Count] Accepted: $($response.Patient.PatientId)"
        }
        else {
            $failed++

            Write-Warning "[$i/$Count] Rejected: $ack"
        }
    }
    catch {
        $failed++

        Write-Warning "[$i/$Count] Failed: $($_.Exception.Message)"
    }
}

Write-Host ""
Write-Host "Seeding complete."
Write-Host "Accepted: $successful"
Write-Host "Failed:   $failed"