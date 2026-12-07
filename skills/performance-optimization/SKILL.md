---
name: performance-optimization
description: Diagnose slow or resource-heavy software, design comparable benchmarks, profile bottlenecks, and verify optimizations across languages and runtimes. Use for latency, throughput, responsiveness, CPU, memory, I/O, cost, or build-time investigations.
license: MIT
---

# Performance and Optimization

## Define the operation

- Identify the entry point, completion boundary, expected output, representative workload, and primary metric. Use the project's performance budget or state what comparison would justify a change. Keep phases such as startup, steady state, and recovery separate when they behave differently.
- Record correctness and secondary performance constraints before testing. Include completion, output integrity, and recovery semantics where applicable. A visible success state must mean the same thing in both versions.
- Reuse relevant measurements when they answer the same question. Respect the requested scope when profiling or changing code. Use an isolated test destination and equivalent starting state for runs that write data.

## Establish a comparison

- Identify what actually ran. Record the source revision and local changes, and bind each run to its executable, deployed revision, bundle, or other runtime artifact. Record runtime and build settings, relevant dependencies, environment, and tool versions.
- Match input size and shape, concurrency or offered load, starting data, cache state, and output requirements. Check the observed state before labeling a run cold or warm. Reset mutable fixtures by preparing fresh test copies. Separate build or fixture preparation and after-run inspection from timing. Include the work required by the normal entry point before it reports completion.
- Repeat baseline and candidate under the same protocol. Interleave the runs when drift or warmup matters. Choose sample size for the observed variation and the effect worth detecting. Record run order, individual samples, errors, and timeouts. Tail latency needs enough observations to interpret, and throughput needs the same definition of completed work.
- Capture detailed traces separately when instrumentation changes the timing. If a baseline, a matched condition, or enough samples are unavailable, state what the measurements can support and which comparisons remain open.

## Locate the limiting work

Trace from the entry point to the observed result, including waiting and downstream effects. Count costly operations per item and per batch. Vary workload size or concurrency when the suspected bottleneck depends on scale.

| Symptom | Evidence to collect first |
| --- | --- |
| CPU or render time dominates | Sampling profile or frame timeline tied to the slow operation |
| More workers stop helping | Queue depth, blocked stacks, and lock wait and hold intervals |
| Storage, database, or network work dominates | Request or query counts, service time, payload sizes, and time waiting or retrying |
| Memory or GC pressure grows | Allocation sites, peak and retained memory, and pause timing |
| Startup, build, or bundle cost grows | Phase durations, dependency or file counts, and artifact size |

Choose a tool that can observe the relevant events on the actual platform. Keep captures bounded and record missing frames, sampling limits, or overhead that affect interpretation. Store raw traces in an approved location and review them for sensitive data before sharing.

Inclusive spans contain nested work. Worker waits and CPU time can overlap, so adding them can exceed elapsed time. Use timestamps to identify the work that holds up completion before estimating a potential gain. For example, 30 seconds attributed to an inclusive writer span with one second in commit spans gives a reason to inspect the writer's other work before estimating what commit batching could save.

## Test one change

- State which path incurs the cost, how often, what change would reduce it, and what observation would disprove the hypothesis. Try the smallest change that isolates that mechanism. Look for repeated work, inefficient algorithms, excess data movement, or serial work on the critical path before adding caching, concurrency, or infrastructure.
- Preserve the guarantees behind checks and state changes. Before reusing a result, establish when it becomes stale. When changing batching, scheduling, or persistence, exercise interruption, retry, or partial failure where those outcomes matter.
- Verify output and behavioral equivalence, then repeat the representative end-to-end comparison. A microbenchmark can establish a local result. Use the full operation to substantiate a user-visible gain. Measure relevant tradeoffs such as peak memory, error rate, CPU, tail latency, or maintenance cost.

## Report the result

Give the workload and artifact identities, protocol, sample counts and raw-result location, baseline and candidate values with units, and the observed variation. Name the denominator for percentage changes. Keep failures and regressions in the evidence. Distinguish a proven reduction in work from a measured speedup and treat a single pair as an observation.

Record the correctness checks, remaining uncertainty, and the decision to retain, revise, or reject the change. For an unresolved bottleneck, identify the next measurement that can change the decision.

## Source

Adapted under MIT from the [Zevarix Rust Performance skill](https://github.com/zevarix/rust-coding-standards/blob/ad3eac4002dc3d512518582f5dd82dfeeae40b25/skills/rust-performance/SKILL.md) and its measurement, profiling, and optimization guides.
