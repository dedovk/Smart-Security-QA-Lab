# Test report — Initial API testing

## Scope

- Health endpoint.
- Device creation, retrieval and deletion.
- Input validation.
- Battery boundary values.
- Detection and retesting of an intentionally introduced defect.

## Environment

- Windows.
- Local FastAPI application served by Uvicorn.
- Postman Desktop.
- Base URL: <http://127.0.0.1:8000>
- Storage: process memory.

## Recorded runs

| Suite | Iterations | Passed checks | Failed checks |
| --- | ---: | ---: | ---: |
| Device lifecycle | 1 | 13 | 0 |
| Validation | 1 | 14 | 0 |
| Battery boundaries — before defect injection | 6 | 20 | 0 |
| Battery boundaries — injected defect | 6 | 21 | 1 |
| Battery boundaries — after fix | 6 | 20 | 0 |

These are separate recorded runs, not a single combined run.

## Findings

The battery boundary suite detected acceptance of battery = 101.
After restoring the upper bound to 100, all boundary checks passed.

## Limitations

- Authentication and authorization are not implemented.
- Data is lost when the server restarts.
- Name boundary coverage is not yet complete.
- Boundary cleanup checks the DELETE response;
  it does not independently retrieve every deleted device afterward.

## Conclusion

The tested scenarios passed in the recorded successful runs.
The controlled defect experiment confirmed that the upper-bound
check detects acceptance of battery = 101.
