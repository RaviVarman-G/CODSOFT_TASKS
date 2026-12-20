# Silent demo with on-screen captions for Task 3: Task Management API
# Run while the server (python app.py) is running:
#   powershell -ExecutionPolicy Bypass -File .\demo.ps1

$base = "http://127.0.0.1:5002/api"
$h = @{"Content-Type"="application/json"}

function Step($text) {
    Write-Host ""
    Write-Host ">> $text" -ForegroundColor Cyan
}
function Note($text) {
    Write-Host "   $text" -ForegroundColor White
    Start-Sleep -Milliseconds 1000
}
function Show($items, $secs = 1.5) {
    $items | Format-Table id, title, status, priority, category, due_date, is_overdue -AutoSize | Out-String | Write-Host
    Start-Sleep -Seconds $secs
}
function Expect-Error($label, $code) {
    Write-Host $label -ForegroundColor Gray
    try { & $code | Out-Null; Write-Host "(no error)" }
    catch {
        $e = $_.ErrorDetails.Message | ConvertFrom-Json
        Write-Host ("{0} - {1}" -f $e.error.code, $e.error.message) -ForegroundColor Red
    }
    Start-Sleep -Milliseconds 1500
}

# ---- quiet setup (screen is cleared afterwards) ----
try {
    $r = Invoke-RestMethod -Method Post -Uri "$base/auth/register" -Headers $h -Body '{"name":"Ravi","email":"ravi@mail.com","password":"secret123"}'
} catch {
    $r = Invoke-RestMethod -Method Post -Uri "$base/auth/login" -Headers $h -Body '{"email":"ravi@mail.com","password":"secret123"}'
}
$auth = @{"Content-Type"="application/json"; "Authorization"="Bearer $($r.token)"}
(Invoke-RestMethod -Uri "$base/tasks?per_page=100" -Headers $auth).data | ForEach-Object {
    Invoke-RestMethod -Method Delete -Uri "$base/tasks/$($_.id)" -Headers $auth | Out-Null
}
foreach ($body in @(
    '{"title":"Submit internship report","priority":"high","category":"Internship","due_date":"2027-01-10"}',
    '{"title":"Buy groceries","priority":"low","category":"Home","due_date":"2027-01-05"}',
    '{"title":"Revise Python notes","priority":"medium","category":"Study"}',
    '{"title":"Pay phone bill","priority":"medium","category":"Home","due_date":"2026-11-30"}')) {
    Invoke-RestMethod -Method Post -Uri "$base/tasks" -Headers $auth -Body $body | Out-Null
}

# ---- the demo ----
Clear-Host
Write-Host "TASK 3: TASK MANAGEMENT API" -ForegroundColor Yellow
Write-Host "Built with Flask + SQLAlchemy + SQLite (routes, controllers, models)" -ForegroundColor Yellow
Write-Host "Secure token login: each user sees only their own tasks" -ForegroundColor White
Start-Sleep -Seconds 3

Step "1. Add a task (POST /api/tasks)"
Note "Priority, category and due date are optional extras."
$new = Invoke-RestMethod -Method Post -Uri "$base/tasks" -Headers $auth -Body '{"title":"Prepare LinkedIn post","priority":"high","category":"Internship","due_date":"2026-12-25"}'
Show $new

Step "2. List all tasks (GET /api/tasks)"
Note "Newest first by default."
Show (Invoke-RestMethod -Uri "$base/tasks" -Headers $auth).data 2

Step "3. Mark a task completed (PATCH /complete)"
Show (Invoke-RestMethod -Method Patch -Uri "$base/tasks/$($new.id)/complete" -Headers $auth)

Step "4. Filter: completed tasks only (?status=completed)"
Show (Invoke-RestMethod -Uri "$base/tasks?status=completed" -Headers $auth).data

Step "5. Filter: pending tasks only (?status=pending)"
Show (Invoke-RestMethod -Uri "$base/tasks?status=pending" -Headers $auth).data 2

Step "6. Search (?q=python)"
Note "Searches titles and descriptions."
Show (Invoke-RestMethod -Uri "$base/tasks?q=python" -Headers $auth).data

Step "7. Sort by priority, high first (?sort=priority&order=desc)"
Show (Invoke-RestMethod -Uri "$base/tasks?sort=priority&order=desc" -Headers $auth).data 2

Step "8. Overdue tasks (?overdue=true)"
Show (Invoke-RestMethod -Uri "$base/tasks?overdue=true" -Headers $auth).data

Step "9. Update (PATCH): lower priority, change due date"
Show (Invoke-RestMethod -Method Patch -Uri "$base/tasks/$($new.id)" -Headers $auth -Body '{"priority":"low","due_date":"2026-12-28"}')

Step "10. Delete (DELETE)"
Invoke-RestMethod -Method Delete -Uri "$base/tasks/$($new.id)" -Headers $auth | Out-Null
Write-Host "Task deleted (204 No Content)" -ForegroundColor Green
Start-Sleep -Milliseconds 1500

Step "11. Error handling: clear status codes and messages"
Expect-Error "Invalid data:" { Invoke-RestMethod -Method Post -Uri "$base/tasks" -Headers $auth -Body '{"title":"","priority":"urgent"}' }
Expect-Error "No login token:" { Invoke-RestMethod -Uri "$base/tasks" }
Expect-Error "Task not found:" { Invoke-RestMethod -Uri "$base/tasks/9999" -Headers $auth }

Write-Host ""
Write-Host "Live API docs (Swagger): http://127.0.0.1:5002/docs" -ForegroundColor Green
Write-Host "Code: github.com/RaviVarman-G/CODSOFT_TASKS" -ForegroundColor Yellow
Start-Sleep -Seconds 4
