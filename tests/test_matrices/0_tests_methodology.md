22. General template for future classes
When creating tests for another class, use this thought process:

Step 1 — Identify architectural role
Ask:

Is this:

- Domain entity?
- Domain service?
- Application/use-case service?
- Inbound adapter?
- Outbound adapter?
- Repository?
- External API client?

The answer determines what should be mocked.

Step 2 — Identify the contract
Find:

interface / abstract class / public API

Ask:

What behavior does this class promise to provide?

Test that behavior first.

Step 3 — Identify dependencies
Separate them into:

Internal dependencies
External dependencies
Infrastructure dependencies

External/infrastructure dependencies are usually candidates for mocks in unit
tests.

Step 4 — Enumerate meaningful branches
Look for:

if
else
try
except
match
early return
empty collections
optional values
exceptions
state transitions

Each meaningful behavioral branch should have an appropriate test.

Step 5 — Test the happy path
Ask:

What happens when everything works?

Step 6 — Test expected failure paths
Ask:

What happens when a dependency fails?

Step 7 — Test boundary conditions
Ask:

What happens with empty, missing, minimum, maximum, duplicate, or unusual
input?

Only add cases that have meaningful behavior.

Step 8 — Don't test dependencies
Do not test:

Python
urllib
DSPy
Ollama
SQLAlchemy
FastAPI

Test how your class uses them.

Step 9 — Separate unit and integration tests
Ask:

Does this test require a real external component?

If yes:

Integration test

If no:

Unit test

Step 10 — Review coupling
For every mock/assertion, ask:

If I refactor the implementation without changing its behavior, should this
test still pass?

If the answer is "no", the test may be too coupled to implementation details.

Step 11 — Document intentional decisions
For unusual behavior, add a comment explaining:

WHY this behavior is tested
WHY another seemingly obvious test is not included
WHICH architectural boundary is being protected