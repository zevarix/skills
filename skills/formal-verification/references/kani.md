# Prove a table fits in a buffer with Kani

Use [Kani's setup guide](https://model-checking.github.io/kani/install-guide.html) for a supported environment. Run the example in a new, empty working directory. It uses two files and no Cargo dependencies.

## State the contract

A table starts at byte `start` and has `entries` records of 12 bytes each. The buffer length is `limit`. Return the exact exclusive end if the entire table fits, otherwise return `None`. An empty table may start at the end of the buffer.

Save this implementation and its ordinary tests as `table.rs`.

```rust
pub fn table_end(start: u32, entries: u32, limit: u32) -> Option<u32> {
    let bytes = entries.checked_mul(12)?;
    let end = start.checked_add(bytes)?;
    (end <= limit).then_some(end)
}

#[cfg(test)]
mod tests {
    use super::table_end;

    #[test]
    fn accepts_exact_fits_and_rejects_excess() {
        assert_eq!(table_end(2, 1, 14), Some(14));
        assert_eq!(table_end(2, 1, 13), None);
        assert_eq!(table_end(7, 0, 7), Some(7));
        assert_eq!(table_end(8, 0, 7), None);
        assert_eq!(table_end(u32::MAX, 1, u32::MAX), None);
        assert_eq!(table_end(0, 1 << 30, u32::MAX), None);
    }
}
```

Save the harness as `proof.rs`. Use the mathematical end as the reference. Its maximum is 13 times `u32::MAX`, which fits in `u64`. Check the whole optional result to catch incorrect rejection as well as incorrect acceptance.

```rust
mod table;

#[kani::proof]
fn table_contract() {
    let start: u32 = kani::any();
    let entries: u32 = kani::any();
    let limit: u32 = kani::any();

    let end = u64::from(start) + 12 * u64::from(entries);
    let bound = u64::from(limit);
    let expected = (end <= bound).then_some(end);
    let actual = table::table_end(start, entries, limit).map(u64::from);

    kani::cover!(entries > 0 && end == bound, "nonempty exact fit");
    kani::cover!(end == bound + 1, "one byte too long");
    kani::cover!(end > u64::from(u32::MAX), "end exceeds u32");
    assert!(actual == expected);
}
```

## Check the evidence

```sh
rustc --edition=2024 --test table.rs -o table_tests
./table_tests
kani --version
kani proof.rs --harness table_contract
```

Look for one passing Rust test, a successful equality assertion and three satisfied coverage goals. Coverage shows that an input exists for each case. The assertion checks the result for every modeled input. Inspect [individual results](https://model-checking.github.io/kani/verification-results.html) even when the process exits successfully.

To see how a successful summary can mislead, use a disposable copy of the clean example. Insert `kani::assume(end < bound);` just before the three coverage goals and rerun Kani. With Kani 0.68.0 the assertion still passes while **zero of three** goals are satisfied. That assumption excludes exact fits and all rejections. Discard this copy.

In separate disposable copies of the original example, change only `table.rs` and rerun the same harness.

| Change | Witness to try | Expected disagreement |
| --- | --- | --- |
| Replace `end <= limit` with `end < limit` | `(2, 1, 14)` | Rejects an exact fit |
| Replace `start.checked_add(bytes)?` with `start.wrapping_add(bytes)` | `(u32::MAX, 1, u32::MAX)` | Returns 11 for an out-of-range end |

Require `actual == expected` to fail for each change. Return to the untouched source and repeat the clean commands. The proof covers the calculation. Test the caller separately to check how it obtains the buffer length and handles rejection before accessing bytes.

## Apply it to an existing crate

- For a self-contained module, import the real file with a relative Rust path attribute in the proof root. Use the crate build when features, dependencies, visibility or target settings matter. Check that conditional compilation selects the same implementation.
- In a Cargo project, follow its existing proof conventions. For example, place an internal harness behind `#[cfg(kani)]` and run `cargo kani --harness table_contract` from the relevant package. Account for the project's configuration lint policy. Check the selected harness names and run ordinary builds and tests without Kani.
- Leave reachability and unwinding checks enabled. If a loop is expensive, justify a sufficient bound or state which range remains open. For parsers, separate short inputs from complete headers and account for every length. For a stateful caller, test that rejected work leaves the destination unchanged.
