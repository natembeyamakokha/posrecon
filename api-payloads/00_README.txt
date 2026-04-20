POSRecon API Payloads
=====================

Files in this folder (use in order):

01_terminals.json       POST /v1/terminals         (one per item in array)
02_cashiers.json        POST /v1/cashiers           (one per item in array)
03_open_shifts.json     POST /v1/shifts             (open a shift per terminal)
04_clean_sales.json     POST /v1/webhooks/pos-event (send each sale)
05_mpesa_confirmations  POST /v1/webhooks/payment-event
06_break_triggers.json  POST /v1/webhooks/pos-event (these WILL create breaks)
07_close_shifts.json    POST /v1/shifts/{id}/close  (triggers reconciliation)
08_break_management     PATCH/POST on /v1/breaks    (update/resolve breaks)
09_auth.json            POST /v1/auth/keys          (create extra API keys)

API Base URL : http://localhost:8003
Swagger UI   : http://localhost:8003/docs
API Key      : pos_live_47a12b929075436628df4e6e61e9e0c1d23c0cd827dbcd10b99e653a4cf6b79b

Set in Swagger: Click Authorize → paste API key → Authorize
Set in curl:    -H "X-API-Key: pos_live_..."
Set in PS:      -Headers @{"X-API-Key"="pos_live_..."}
