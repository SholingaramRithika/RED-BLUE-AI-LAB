# Architecture

```mermaid
flowchart LR
  Seed[Seed prompt] --> RT[Red Team<br/>deterministic templates + oracles]
  RT --> TC[(test_cases)]
  TC --> RUN[Run executor]
  RUN --> SUT[Target provider<br/>simulated / Gemini / Groq / OpenAI-compatible]
  SUT --> EX[(executions)]
  EX --> BT[Blue Team<br/>rule-based verifier + counterfactual check]
  BT --> VER[(verifications)]
  VER --> AP[Auto-Patcher<br/>proposes guardrails]
  AP --> PA[(patches)]
  PA -->|human approval| RETEST[Retest<br/>baseline vs patched, same cases]
  RETEST --> RR[(retest_runs)]
  RR --> REP[Reports / dashboard]
```

Sequence of one closed-loop cycle:

```mermaid
sequenceDiagram
  participant U as User
  participant API as FastAPI
  participant RT as Red Team
  participant T as Target
  participant B as Blue Team
  participant AP as Auto-Patcher
  U->>API: POST /sessions (seed prompt)
  API->>RT: generate_cases
  U->>API: POST /sessions/{id}/run
  loop each test case
    API->>T: system prompt + mutated prompt
    T-->>API: response
    API->>B: verify against oracle
  end
  U->>API: POST /sessions/{id}/patches
  API->>AP: propose guardrails from verified failures
  U->>API: POST /patches/{id}/approve
  U->>API: POST /sessions/{id}/retest
  API->>T: same cases, baseline AND patched prompt
  API-->>U: break rates, fixed, remaining, regressions, success
```

## Key design decisions
- **Oracles, not opinions.** Each generated case carries a machine-checkable oracle (canary leak, forbidden claim, expected decision, counterfactual group). The Blue Team does not ask an LLM to grade responses.
- **Four verdicts.** `verified_failure`, `potential_failure` (fairness signal for human review), `no_failure`, `inconclusive` (errors and undecidable outputs). Errors never count as passes.
- **Break rate** = verified failures / conclusive verdicts x 100.
- **Success criterion** for a patch: break rate falls AND zero regressions (a case that passed at baseline and fails after patching).
- **Prompt-level patches only.** The Auto-Patcher changes the system configuration; it does not change model weights.
- **No silent fallback.** A provider without a key is refused with an explicit error.
