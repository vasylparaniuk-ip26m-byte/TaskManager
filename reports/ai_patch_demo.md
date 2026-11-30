
# AI Patch Suggestion Demonstration

## 1. Detected problem

During Task 4, an SQL query contained an incorrect table name.

Error:
`sqlite3.OperationalError: no such table: task`

## 2. AI-generated patch

AI tool: ChatGPT

File: `app.py`

Original code:
```python
cursor.execute("SELECT * FROM task")
```

Suggested correction:
```python
cursor.execute("SELECT * FROM tasks ORDER BY id")
```

## 3. Explanation

The database table is named `tasks`, not `task`.
The corrected query uses the proper table name and
preserves deterministic ordering by task ID.

## 4. Developer validation

- [x] AI suggestion reviewed
- [x] SQL correction verified
- [x] Automated tests executed
- [x] All tests passed after correction

## 5. Validation results

| Metric | Result |
|---|---:|
| Tests before fix | 8 passed, 2 failed |
| Tests after fix | 10 passed |
| AI suggestion | Accepted |

## 6. Final decision

The developer reviewed and accepted the AI-generated
correction after successful automated testing.
