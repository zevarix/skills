---
name: formal-verification
description: Use when deciding whether to prove a software invariant, writing or reviewing a formal proof or model-checking harness, investigating counterexamples, or checking whether a passing proof is meaningful. Includes Rust and Kani guidance for bounds, parsers, arithmetic and state transitions.
---

# Formal Verification

Start with one decision where a wrong answer has a concrete cost. State what must hold, run the strongest practical check, and report exactly what the evidence supports.

## Choose the claim

1. Read the relevant requirements, code, callers and tests at the candidate revision. Identify the value or state that matters and where an incorrect decision would first have an effect.
2. Write the contract before the harness. Name the inputs, valid starting states, allowed transitions, exact outputs and rejection behavior. Include what must remain unchanged on failure. Resolve conflicting requirements before treating either version as the specification.
3. Choose the cheapest method that answers the question. Use a proof for a precise property over many possible inputs or transitions. For a small finite domain, exhaustive enumeration may suffice. For timing, real devices, filesystem behavior or usability, exercise the actual system. Split mixed questions and pursue each part with the appropriate method.

Follow the project's standards and authority. Keep proof tooling optional unless the project already requires it. Get separate authorization for changes to shared environments, dependencies or CI policy when required. Use synthetic fixtures and keep private inputs and traces local.

## Connect the proof to the code

- Call the production function. Keep its types, configuration, error paths and target widths intact. If extraction is needed, verify the callers still use the same logic in the same order. If using a separate model, explain how each modeled action maps to the implementation and test that correspondence.
- Build the expected result from the contract. Use a different calculation, a wider numeric type with demonstrated headroom, a truth table or a simple state model. Avoid repeating the implementation's branch conditions or deriving policy limits from the code under test.
- Check both directions. Every permitted input must succeed with the right value. Every forbidden input must fail as specified. An implication that only inspects successful outputs can pass when the function rejects everything.
- Justify each assumption with a caller guarantee or requirement. Keep malformed inputs in scope when validating them is the function's job. For an inductive proof, check initialization and preservation separately. For bounded sequences state the step limit and check intermediate states.
- Exercise the caller with ordinary tests. Check conversion before arithmetic, validation before use, failure after partial progress, and externally visible state. A proof of an offset calculation alone says nothing about which file was opened.

For Rust, consult [the Kani example](references/kani.md) for a complete standalone run, Cargo integration choices and ways to check the proof itself.

## Challenge the evidence

1. Record the revision, configuration, tool versions, target and command. Confirm that the intended harnesses ran and that the result covers the current source. Inspect individual assertion results, warnings and loop bounds. Demonstrate that relevant branches are reachable under the actual assumptions, including exact fits and rejections. An unreachable assertion establishes nothing about its intended case. A satisfied coverage goal demonstrates existence only.
2. For a counterexample, reproduce the smallest useful input against the real code. Determine whether the mismatch lies in the implementation, specification, assumptions or model. Preserve a confirmed defect as an ordinary regression test. Fix only within scope and repeat the checks.
3. Once the clean proof passes, introduce one plausible defect at a time in a separate disposable copy of that revision. Keep the specification fixed. Require the intended assertion to fail. Compilation errors, unrelated panics and timeouts do not count. Investigate surviving changes for equivalent behavior, missing inputs or weak assertions. Never submit the altered copies. Rerun the unmodified candidate and its relevant ordinary tests.
4. Treat a timeout, insufficient unwinding, reachable unsupported operation or missing tool as incomplete evidence. Isolate the expensive step, split the domain with no gaps, or prove a smaller named claim. Keep the original gap visible. Never drop checks or assume the desired result to make a run pass.

## Report the boundary

Lead with the property and verdict. Distinguish a verified claim under stated conditions, a counterexample and an inconclusive run. Give the scope, assumptions, bounds, evidence of reachability, faults detected or missed, clean rerun and remaining caller obligations. Separate proof results from test results. Include reproduction commands and elapsed time when cost matters, identifying cached runs. Recheck affected claims when the reviewed code, model or assumptions change.
