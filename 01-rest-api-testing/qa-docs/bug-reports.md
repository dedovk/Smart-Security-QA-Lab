# Bug reports

## BUG-DEVICE-004 — POST /devices accepts battery = 101

**Origin:** Intentionally introduced training defect.
**Status:** Closed after retesting.

### Requirement

battery must be an integer from 0 to 100 inclusive.

### Preconditions

- Local API is running.
- The implementation temporarily uses le=101.

### Steps to reproduce

1. Send POST /devices with Content-Type: application/json.
2. Use this body:
   {"name": "Boundary Sensor", "type": "motion", "battery": 101}
3. Inspect the response and the boundary test result.

### Expected result

- HTTP 422 with a validation error for battery.
- No device is created.

### Actual result

- HTTP 201; the response contains battery = 101 and a generated ID.
- AssertionError: expected response to have status code 422 but got 201.
- The run completed with 21 passed checks and 1 failed check.

### Cleanup

DELETE for the returned ID responded with 204 and an empty body.

### Fix and retest

Restored le=100. The same boundary dataset then completed with
20 passed checks, 0 failed checks and 0 errors. The request with
battery = 101 returned 422.

### Evidence

Before/after Postman Runner screenshots supplied in the learning chat.
Screenshots are not yet stored in this repository.
