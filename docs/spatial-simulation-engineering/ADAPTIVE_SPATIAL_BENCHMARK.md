# Adaptive spatial benchmark

Windows, Intel Core i5-11400H, approximately 16 GB RAM, Rust 1.100.1 release. Same fixtures, seed, 128 cm cells, 220 cm radius, three population sizes and distributions as the previous [spatial benchmark](SPATIAL_BENCHMARK.md). Sixty-four fixed queries over five independent rebuilds yielded 320 samples per row. Before timing the first repetition the harness compared all three strategy results to the independent vector scan. Timed order of AUTO and the scan alternated. Forced methods followed those measurements. Requested allocator bytes exclude fixture input, transport and allocator metadata.

Run `cargo run --release -p sdk-core --example spatial_bench`.

| Fixture | Points | AUTO p50/p95/p99 µs | Oracle p50/p95/p99 µs | Forced grid p95 µs | Forced scan p95 µs | AUTO grid picks |
| --- | ---: | --- | --- | ---: | ---: | ---: |
| uniform | 1,000 | 5.9/7.8/8.3 | 2.0/2.2/2.4 | 6.9 | 5.2 | 0/320 |
| uniform | 10,000 | 8.9/12.6/18.3 | 18.0/23.6/35.3 | 9.1 | 77.9 | 320/320 |
| uniform | 50,000 | 15.0/22.8/38.4 | 91.4/140.7/179.1 | 14.8 | 383.0 | 320/320 |
| clustered | 1,000 | 6.7/7.8/8.6 | 4.3/5.2/7.1 | 12.3 | 6.3 | 0/320 |
| clustered | 10,000 | 64.5/73.4/89.8 | 40.4/51.2/62.2 | 60.3 | 66.7 | 0/320 |
| clustered | 50,000 | 340.8/463.1/530.3 | 268.7/402.6/559.8 | 428.3 | 442.2 | 0/320 |
| boundary | 1,000 | 5.8/7.5/7.8 | 1.7/1.9/2.0 | 4.5 | 5.0 | 0/320 |
| boundary | 10,000 | 6.0/7.8/15.4 | 15.3/16.0/29.5 | 5.1 | 72.8 | 320/320 |
| boundary | 50,000 | 11.3/15.0/21.9 | 82.8/141.0/180.9 | 9.5 | 378.7 | 320/320 |

## Comparison with previous 50,000-point runs

| Distribution | Prior grid p95 µs | Prior scan p95 µs | Current AUTO p95 µs | Current oracle p95 µs |
| --- | ---: | ---: | ---: | ---: |
| uniform | 34.8 | 185.9 | 22.8 | 140.7 |
| clustered | 1034.3 | 644.9 | 463.1 | 402.6 |
| boundary | 20.9 | 125.7 | 15.0 | 141.0 |

At 50,000 clustered points, AUTO reduced the prior grid p95 from 1,034.3 to 463.1 µs. The independent scan still led at 402.6 µs. Forced grid also beat AUTO on the clustered row in this run. Both the better result sort and dense scan layout changed from the prior version, so the total improvement cannot be attributed to selection alone. Profile representative clustered conditions before proposing a hierarchy. The prior and current oracle timings show run-to-run variation even on equivalent fixtures.

## Mutation, allocation, and estimated selection overhead

Mutation timings are median batch averages. Index memory is the maximum live requested count at build completion. Query scratch measures peak added requests for AUTO. Column “AUTO − forced” is the median paired elapsed difference against the forced strategy AUTO selected. It includes order and cache effects and is an estimate of added selection cost.

| Fixture | Points | Insert ns | Move ns | Remove ns | Index bytes | Query scratch bytes | AUTO − forced µs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| uniform | 1,000 | 516 | 622 | 360 | 238,840 | 231 | 1.7 |
| uniform | 10,000 | 596 | 766 | 448 | 2,328,608 | 1,152 | 2.3 |
| uniform | 50,000 | 626 | 1,006 | 494 | 11,068,928 | 2,304 | 5.7 |
| clustered | 1,000 | 474 | 463 | 264 | 202,360 | 9,216 | 0.9 |
| clustered | 10,000 | 411 | 462 | 281 | 2,024,976 | 147,456 | 6.2 |
| clustered | 50,000 | 437 | 494 | 269 | 10,413,856 | 589,824 | 10.1 |
| boundary | 1,000 | 435 | 554 | 299 | 240,296 | 231 | 1.6 |
| boundary | 10,000 | 562 | 755 | 417 | 2,379,280 | 576 | 1.3 |
| boundary | 50,000 | 645 | 984 | 488 | 11,356,960 | 2,304 | 4.4 |
