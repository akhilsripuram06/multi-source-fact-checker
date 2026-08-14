# Multi-Source Fact Checker

A Python-based multi-source fact-checking agent that answers factual questions by consulting multiple independent sources, validating the returned evidence, handling source failures, comparing available evidence, and reporting a confidence score.

The system was built as an AI Engineering assessment project focused on **graceful degradation**: when a source fails, times out, returns malformed data, or provides irrelevant information, the agent detects the problem instead of silently treating the source as reliable.

---

## Overview

The agent can query three different types of sources:

- **Wikipedia** — public external API
- **Ollama** — local language model
- **Reference CSV** — deterministic file-based reference data

The agent does not blindly trust the first source that responds.

Instead, it:

1. Receives a factual question.
2. Plans which sources are relevant to the question.
3. Queries the selected sources.
4. Validates whether each response actually answers the question.
5. Detects failures, empty responses, malformed responses, and irrelevant evidence.
6. Continues with the remaining sources when a source fails.
7. Extracts and normalizes key facts from successful responses.
8. Compares evidence between successful sources.
9. Selects the best-supported answer.
10. Calculates a confidence score based on source availability and agreement.
11. Returns a structured result showing which sources succeeded and failed.

The system is designed so that a source failure is **visible rather than silently ignored**.

---

## Architecture

```text
                         User Question
                              |
                              v
                    +-------------------+
                    |   Source Planner  |
                    +-------------------+
                              |
                 Determines relevant sources
                              |
              +---------------+---------------+
              |               |               |
              v               v               v
         Wikipedia         Ollama       Reference CSV
          API source      Local model    File source
              |               |               |
              +---------------+---------------+
                              |
                              v
                    +-------------------+
                    | Evidence Validator|
                    +-------------------+
                              |
                   +----------+----------+
                   |                     |
                Valid                  Invalid
                   |                     |
                   v                     v
             Use as evidence      Record failure
                   |              and continue
                   +----------+----------+
                              |
                              v
                    +-------------------+
                    | Answer Selection  |
                    +-------------------+
                              |
                              v
                    +-------------------+
                    | Confidence Engine  |
                    +-------------------+
                              |
                              v
                    Structured Result

Project Structure

multi-source-fact-checker/
│
├── app/
│   ├── __init__.py
│   ├── agent.py
│   ├── confidence.py
│   ├── evidence.py
│   ├── main.py
│   ├── models.py
│   ├── planner.py
│   │
│   └── sources/
│       ├── __init__.py
│       ├── csv_source.py
│       ├── ollama.py
│       └── wikipedia.py
│
├── data/
│   └── reference_data.csv
│
├── tests/
│   ├── __init__.py
│   ├── test_agent.py
│   ├── test_confidence.py
│   ├── test_evidence.py
│   ├── test_planner.py
│   └── test_wikipedia.py
│
├── .env.example
├── .gitignore
├── README.md
└── requirements.txt

Main Components
app/agent.py

Contains the main FactCheckingAgent.

It coordinates the complete workflow:

Source planning
Source querying
Failure handling
Evidence validation
Answer extraction
Conflict detection
Answer selection
Confidence calculation
Explanation generation

The agent continues when individual sources fail rather than terminating the entire fact-check.

app/planner.py

Determines which sources are relevant to a question.

For example, Microsoft-specific questions can use the reference CSV, while unrelated questions such as questions about Mars do not use the Microsoft reference data.

This prevents the system from querying irrelevant sources unnecessarily.

app/evidence.py

Validates whether a source response actually answers the question.

This is separate from checking whether the HTTP/API request succeeded.

For example:

Question:
Who is the CEO of Microsoft?


Returned response:
Microsoft is an American technology company headquartered
in Redmond, Washington.

The request itself may have succeeded, but the response does not answer the question.

The evidence validator therefore rejects it rather than treating it as valid evidence.

The validator also handles:

Empty answers
Error-like responses
Irrelevant answers
Invalid answers
Existing source failures
app/confidence.py

Calculates confidence using two factors:

1. Source Availability

The proportion of planned sources that successfully returned valid evidence:

successful sources / total planned sources

This contributes 60% of the confidence score.

2. Source Agreement

The level of agreement between successful sources.

This contributes 40% of the confidence score.

The overall calculation is:

confidence =
    availability_score × 0.6
    +
    agreement_score × 0.4

If one or more planned sources fail, the system also applies a configured confidence ceiling so that incomplete evidence cannot receive maximum confidence.

The confidence score is a measure of evidence quality within this system. It should not be interpreted as a statistical probability that an answer is objectively true.

app/sources/wikipedia.py

Queries the Wikipedia public API.

The source:

Searches Wikipedia.
Evaluates the returned search results.
Selects the most relevant result.
Retrieves the corresponding page information.
Validates that the response contains information relevant to the question.

The implementation handles:

HTTP errors
Connection errors
Timeouts
Invalid JSON
Empty responses
Missing search results
Malformed search responses
Irrelevant search results

A technically successful API response can still be rejected if the returned page does not answer the question.

app/sources/ollama.py

Uses a locally running Ollama model as an independent source of evidence.

The local model provides an additional perspective without relying on another external API.

Its response is passed through the same evidence validation and answer extraction process before being used in the final result.

app/sources/csv_source.py

Provides deterministic reference information from:

data/reference_data.csv

The CSV acts as a simple file-based source of reference facts for supported entities and attributes.

The planner determines when this source is relevant instead of automatically querying it for every question.

app/models.py

Contains the structured models used by the application.

These models represent:

Individual source results
Source status
Final fact-check results
Confidence
Explanations

This allows the application to return a predictable structured result.

app/main.py

Provides the command-line entry point.

Questions can be supplied directly from the terminal:

python -m app.main "Who is the CEO of Microsoft?"
Graceful Degradation

Graceful degradation is a central design goal of this project.

A source can fail for several reasons:

Wikipedia
    ↓
timeout
HTTP error
connection error
malformed response
empty response
irrelevant result

The agent does not crash or silently remove the source.

Instead, it records the failure and continues with the remaining sources.

For example:

Wikipedia → failed
Ollama → succeeded
Reference CSV → succeeded

The final result reports:

2 of 3 sources succeeded
1 source failed
Confidence reduced

This allows the user to understand why the answer has lower confidence.

Irrelevant Evidence Handling

A source can technically respond successfully while still providing irrelevant information.

For example:

Question:
Who is the CEO of Microsoft?

A search result might return:

Microsoft Corporation is an American technology company
headquartered in Redmond, Washington.

The API request succeeded, but this information does not identify the CEO.

The system therefore treats the evidence as invalid.

This distinction is important:

Transport/API success
        ≠
Relevant factual evidence

The project explicitly validates the content before allowing it to influence the final answer.

Answer Selection

Successful source responses are normalized into key facts before comparison.

For example:

Satya Nadella, since 2014.

can be normalized to:

satya nadella

Similarly:

Microsoft was founded on April 4, 1975.

can be normalized to:

1975

This allows semantically equivalent answers from different sources to be compared.

When multiple successful sources agree, the system selects the commonly supported fact.

When sources provide genuinely conflicting valid evidence, the system does not silently hide the disagreement.

Example Runs
Example 1 — All Sources Succeed

Question:

Where is Microsoft's headquarters?

Example result:

Wikipedia      ✓
Ollama         ✓
Reference CSV  ✓


Answer:
Redmond, Washington


Confidence:
1.0

When all three sources provide consistent evidence, the system can produce a high-confidence result.

Example 2 — One Source Fails

Question:

Who is the CEO of Microsoft?

Example:

Wikipedia      ✗
Ollama         ✓
Reference CSV  ✓

The agent continues instead of terminating.

Example final answer:

Satya Nadella

The result explicitly reports that Wikipedia failed and confidence is reduced because one planned source was unavailable or invalid.

Example 3 — Invalid / Non-existent Fact

Question:

What is the capital of Mars?

The system should not invent a capital.

An irrelevant Wikipedia result can be rejected while a valid Ollama response explains that Mars has no capital.

Example:

Wikipedia      ✗
Ollama         ✓


Answer:
There is no capital of Mars.


Confidence:
0.5

This demonstrates that the system can still return a useful answer when only one source provides valid evidence, while making the uncertainty visible.

Example 4 — All Sources Fail

If all available sources fail or provide invalid evidence, the system returns:

Unable to determine an answer from the available sources.

with:

confidence = 0.0

The system does not silently guess.

Structured Output

The application returns a structured result containing:

question
answer
confidence
explanation
sources

Each source records:

source
status
answer
error

Example structure:

{
  "question": "Who is the CEO of Microsoft?",
  "answer": "Satya Nadella",
  "confidence": 0.79,
  "explanation": "2 of 3 sources succeeded; 1 failed.",
  "sources": [
    {
      "source": "wikipedia",
      "status": "failure",
      "answer": null,
      "error": "Source did not provide the requested CEO"
    },
    {
      "source": "ollama",
      "status": "success",
      "answer": "Satya Nadella",
      "error": null
    },
    {
      "source": "reference_csv",
      "status": "success",
      "answer": "Satya Nadella",
      "error": null
    }
  ]
}

This makes source availability and evidence quality visible to the user.

Installation
Requirements
Python 3.9+
Ollama
A locally available Ollama model
Internet access for the Wikipedia API

Create and activate a virtual environment:

python3 -m venv .venv
source .venv/bin/activate

Install dependencies:

pip install -r requirements.txt
Ollama Setup

Install Ollama and make sure the Ollama service is running.

Pull the model configured by the application.

For example:

ollama pull llama3.2

The exact model can depend on the local configuration.

Verify that Ollama is available before running the application.

Running the Application

Run:

python -m app.main "Who is the CEO of Microsoft?"

Other example questions:

python -m app.main "When was Microsoft founded?"
python -m app.main "Where is Microsoft's headquarters?"
python -m app.main "What is the capital of Mars?"
python -m app.main "Who is the president of the Moon?"
Testing

The project uses pytest.

Run the complete test suite:

pytest -v

Current test status:

41 passed

The tests cover:

Agent orchestration
Source failure handling
Source continuation
Conflict detection
Confidence calculation
Source agreement
Evidence validation
Irrelevant evidence rejection
Empty answers
Error-like responses
Source planning
Duplicate source prevention
Wikipedia API behaviour
HTTP failures
Connection failures
Timeout handling
Invalid JSON
Empty responses
Search result selection
Irrelevant search results
Mars-related invalid evidence
Equivalent answers
Error Handling

The system explicitly handles individual source failures.

For example:

Querying wikipedia...
✗ wikipedia failed


Querying ollama...
✓ ollama succeeded


Querying reference_csv...
✓ reference_csv succeeded

The failure is preserved in the final structured result.

The system therefore avoids two common failure modes:

Silent omission

A failed source is not simply removed from the final explanation.

Silent guessing

If the available evidence is insufficient, the system does not pretend to know the answer.

Design Decisions
Separate planning from execution

The planner determines which sources are relevant before the agent queries them.

This makes the system easier to extend with additional sources.

Separate transport success from evidence validity

A source can return HTTP 200 and still provide irrelevant information.

The evidence validator therefore operates independently from the source transport layer.

Preserve failures

Failed sources remain visible in the final result so that users understand why confidence changed.

Use independent source types

The project combines:

External API data
Local model output
Deterministic file-based data

This provides different forms of evidence rather than relying entirely on one mechanism.

Fail safely

When evidence is insufficient, the system returns uncertainty rather than inventing an answer.

Current Limitations

The current implementation uses rule-based extraction and validation for several supported fact types.

Examples include:

CEO names
Founding years
Headquarters locations

The reference CSV contains a limited set of entities and attributes.

Wikipedia search results can occasionally be ambiguous, so additional evidence validation is used to prevent irrelevant pages from being accepted.

Ollama output can vary depending on the model and prompt, so model responses are treated as evidence rather than automatically trusted facts.

The confidence score is currently heuristic rather than statistically calibrated.

Future Improvements

With more development time, I would consider:

Adding more independent public sources
Adding news APIs
Adding source reliability weighting
Improving semantic answer extraction
Using embeddings for evidence comparison
Improving conflict resolution
Expanding the reference dataset
Adding more integration tests
Adding retry and backoff policies
Adding execution metrics and structured logging
Improving confidence calibration against known benchmark questions
Adding source URLs and citations to final answers
Adding a web-based interface
Running sources concurrently where appropriate
Adding persistent evaluation datasets for regression testing
Dependencies

The project uses:

Python
Requests
Pydantic
pytest
python-dotenv

See requirements.txt for the complete dependency list.

Security and Configuration

Environment-specific configuration should be stored in .env.

A template is provided:

.env.example

Secrets and local environment files are excluded through .gitignore.

The local virtual environment is also excluded from version control.

Project Status

The core multi-source fact-checking workflow is implemented and tested.

Current automated test status:

41 passed

The system demonstrates:

Multi-source planning
External API querying
Local model querying
File-based reference data
Evidence validation
Source failure detection
Graceful degradation
Conflict handling
Confidence calculation
Structured results
Automated testing