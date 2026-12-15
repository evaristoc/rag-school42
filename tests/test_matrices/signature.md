
# QuestionAnsweringSignature — Test Design Comments
## Test matrix

### last update

| Behavior | Unit test? | How |
|---|---|---|
| Signature can be defined/constructed successfully | YES | Import the signature and verify it is a subclass of `dspy.Signature` |
| `context` is defined as an input field | YES | Inspect `RAGAnswerSignature.input_fields` |
| `context` has the expected description | YES | Inspect `context` field metadata |
| `query` is defined as an input field | YES | Inspect `RAGAnswerSignature.input_fields` |
| `query` has the expected description | YES | Inspect `query` field metadata |
| `answer` is defined as an output field | YES | Inspect `RAGAnswerSignature.output_fields` |
| `answer` has the expected description | YES | Inspect `answer` field metadata |
| `context` represents `str` | YES, with caution | Verify the Python annotation exposed by the signature |
| `query` represents `str` | YES, with caution | Verify the Python annotation exposed by the signature |
| `answer` represents `str` | YES, with caution | Verify the Python annotation exposed by the signature |
| Input/output direction is correct | YES | Verify `context` and `query` are inputs and `answer` is an output |
| DSPy can use the signature with a real LLM | NO — unit test | Integration/component test using the signature |
| Generated answer is grounded in context | NO — unit test | Behavior of the RAG generation component, not the signature |
| LLM produces factually correct answers | NO — unit test | Requires model evaluation/integration testing |
| DSPy's `InputField` implementation works | NO | DSPy dependency responsibility |
| DSPy's `OutputField` implementation works | NO | DSPy dependency responsibility |


### Old
| Behavior | Unit test? | How |
|---|---|---|
| Signature can be defined/constructed successfully | YES | Import the signature and verify DSPy recognizes it as a `dspy.Signature` |
| `context` is defined as an input field | YES | Inspect the signature's declared fields |
| `context` has the expected description | YES | Inspect the field metadata |
| `question` is defined as an input field | YES | Inspect the signature's declared fields |
| `question` has the expected description | YES | Inspect the field metadata |
| `answer` is defined as an output field | YES | Inspect the signature's declared fields |
| `answer` has the expected description | YES | Inspect the field metadata |
| `context` represents `List[str]` | YES, with caution | Verify the Python annotation exposed by the signature |
| `question` represents `str` | YES, with caution | Verify the Python annotation exposed by the signature |
| `answer` represents `str` | YES, with caution | Verify the Python annotation exposed by the signature |
| Input/output direction is correct | YES | Verify `context` and `question` are input fields and `answer` is an output field |
| DSPy can use the signature with a real LLM | NO — unit test | This belongs to the component/integration tests using the signature |
| Generated answer is grounded in context | NO — unit test | This is behavior of the QA component/LLM, not the signature |
| LLM produces factually correct answers | NO — unit test | Requires model evaluation/integration testing |
| DSPy's `InputField` implementation works | NO | DSPy is the dependency responsible for this |
| DSPy's `OutputField` implementation works | NO | DSPy is the dependency responsible for this |

```text
Why these tests are appropriate
The class contains almost no application logic:

class QuestionAnsweringSignature(dspy.Signature):
    context: List[str] = dspy.InputField(...)
    question: str = dspy.InputField(...)
    answer: str = dspy.OutputField(...)

Its responsibility is essentially to declare a contract:

Inputs
------
context: List[str]
question: str

        |
        v

DSPy generation

        |
        v

Output
------
answer: str

Therefore, the tests should verify that our declaration matches our intended
contract.

They should not attempt to verify that DSPy itself works.

1. Why test that it is a DSPy Signature?
This is the most basic structural test.

We want to catch accidental changes such as:

class QuestionAnsweringSignature:

instead of:

class QuestionAnsweringSignature(dspy.Signature):

The class's entire purpose depends on being a DSPy signature.

Therefore this is a reasonable small test.

2. Why inspect the fields?
The three fields are the actual contract exposed by this class:

context  -> Input
question -> Input
answer   -> Output

If somebody accidentally changes:

answer: str = dspy.InputField(...)

the class may still import successfully, but its semantic contract would be
wrong.

Therefore testing the direction of each field is more valuable than simply
testing that the class exists.

3. Why test the descriptions?
The descriptions are:

context:
"Reference context blocks"

question:
"User query"

answer:
"Factually grounded answer derived from context"

DSPy uses field descriptions as part of the signature's instructions to the
underlying generation mechanism.

Therefore these descriptions are not completely arbitrary comments.

However, I would consider these lower-priority contract tests.

If your school project does not care about maintaining these exact descriptions,
you could omit the individual description assertions.

The more important tests are:

context  -> InputField
question -> InputField
answer   -> OutputField

and their expected types.

4. Why test the types?
The type annotations communicate an important part of the contract:

context: List[str]
question: str
answer: str

In particular:

context
   |
   +-- multiple context blocks
   +-- each block is text

rather than:

context: str

Testing this protects against someone later changing the contract to an
incompatible representation.

Again, this is a contract test, not a test of Python's type system.

We are not testing whether Python understands List[str].

We are testing whether our signature declares the intended type.

5. Why not test actual answer generation?
A test such as:

context = ["Python is a programming language."]
question = "What is Python?"
answer = ...

would not be a unit test of this class.

The signature does not generate the answer.

The architecture is:

QuestionAnsweringSignature
          |
          v
       DSPy
          |
          v
    LLM/provider
          |
          v
       answer

Testing the generated answer would therefore involve DSPy and potentially an
actual LLM.

That belongs to the tests for the component that uses the signature, with
an integration test if real model communication is desired.

6. Why not test whether the answer is factually grounded?
The description says:

"Factually grounded answer derived from context"

but the signature itself cannot enforce that requirement.

It declares the intended behavior; it does not implement it.

This distinction is important:

Signature:
    "The answer should be grounded in context."

LLM/application logic:
    "Actually produce an answer grounded in context."

Therefore a unit test for this class should not pretend that the signature
guarantees grounding.

That behavior should be tested at the appropriate higher-level component.

Important testing decision: keep this suite small
I would not create a large test suite for this class.

There is a risk of ending up with tests like:

test_signature_exists
test_signature_is_class
test_signature_name
test_signature_can_be_imported
test_signature_can_be_instantiated
test_signature_has_three_fields
...

without adding meaningful protection.

For this class, the valuable contract is essentially:

QuestionAnsweringSignature
    |
    +-- context  : InputField[List[str]]
    +-- question : InputField[str]
    +-- answer   : OutputField[str]

So the eventual implementation should probably consist of one or a few focused
tests, potentially grouping several related assertions together.

Architectural consideration
This class belongs very naturally to the infrastructure/application boundary
because it depends directly on DSPy:

Domain
   |
   |  should ideally not know about DSPy
   v
Application
   |
   v
Infrastructure
   |
   +-- QuestionAnsweringSignature
   |
   +-- DSPy

This is another place where the project is making a pragmatic architectural
trade-off.

A stricter architecture could hide DSPy completely behind an abstraction, but
for the scope of this school project, that may introduce unnecessary complexity.

The test should therefore acknowledge the dependency rather than trying to
artificially eliminate it.

What we deliberately do NOT test
This is useful to record for future test decisions.

We do not test:

whether DSPy correctly implements Signature
whether InputField works
whether OutputField works
whether List[str] is valid Python typing
whether the LLM generates good answers
whether answers are factually correct
whether answers are grounded in context
whether Ollama is available
whether the configured model responds correctly
DSPy's prompt-generation internals
Those are responsibilities of other components or dependencies.

The test responsibility here is simply:

Verify that our QuestionAnsweringSignature declares the intended DSPy
contract.
```