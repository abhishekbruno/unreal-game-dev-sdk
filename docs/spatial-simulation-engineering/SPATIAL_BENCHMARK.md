# Spatial benchmark

Measured with Rust 1.100.1 release mode on Windows, Intel Core i5-11400H (6 cores, 12 logical processors) and about 16 GB RAM. The harness used a 128 cm cell edge, a 220 cm radius and 64 query centres sampled from each seeded fixture. It built five independent indexes per row and checked all 64 queries against a separate exhaustive vector scan before timing the first repetition. It alternated query order by repetition. Times are wall time per query, over 320 samples per method. “Boundary” places signed coordinates on, just below or just above cell boundaries. “Clustered” concentrates points in eight separated tight groups.

Run **cargo run --release -p sdk-core --example spatial_bench** from the SDK root.

## Query latency

| Distribution | Points | Grid p50 µs | Grid p95 µs | Scan p50 µs | Scan p95 µs | Mean hits, floored |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| uniform | 1,000 | 4.9 | 7.0 | 1.9 | 2.2 | 1 |
| uniform | 10,000 | 8.1 | 17.5 | 17.9 | 41.3 | 4 |
| uniform | 50,000 | 18.2 | 34.8 | 95.5 | 185.9 | 18 |
| clustered | 1,000 | 11.2 | 19.0 | 5.1 | 7.9 | 71 |
| clustered | 10,000 | 66.6 | 111.1 | 45.6 | 64.6 | 682 |
| clustered | 50,000 | 489.3 | 1034.3 | 312.5 | 644.9 | 3284 |
| boundary | 1,000 | 3.8 | 6.2 | 1.6 | 2.6 | 1 |
| boundary | 10,000 | 6.3 | 10.9 | 15.8 | 25.2 | 2 |
| boundary | 50,000 | 12.1 | 20.9 | 82.1 | 125.7 | 10 |

At 50,000 points the grid improved p95 by 5.34× for uniform data and 6.01× for boundary data. Exhaustive scanning was faster in all three clustered fixtures and in both small sparse fixtures. At 50,000 clustered points grid p95 was 1.60× scan p95. These results describe this synthetic query mix. They do not measure native navigation, frame costs, or combined 64-query tail latency.

## Mutation and allocated-memory measurements

Mutation values are the median of five per-entity batch averages in nanoseconds. Movement shifts every entity across one cell boundary. Memory shows requested allocator bytes rather than RSS. The example uses a counting allocator that forwards to the system allocator. The grid figure excludes caller fixture storage; the scan operates on that existing contiguous fixture and allocates hits. The reported build peak equaled live index bytes in each row. Query scratch is the highest additional requested allocation observed in that method.

| Distribution | Points | Insert ns | Move ns | Remove ns | Index allocated bytes | Grid query scratch bytes | Scan query scratch bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| uniform | 1,000 | 285 | 280 | 177 | 177,288 | 192 | 192 |
| uniform | 10,000 | 341 | 384 | 224 | 1,757,472 | 1,152 | 1,152 |
| uniform | 50,000 | 524 | 798 | 378 | 8,797,776 | 2,304 | 2,304 |
| clustered | 1,000 | 303 | 326 | 191 | 177,288 | 9,216 | 9,216 |
| clustered | 10,000 | 406 | 409 | 228 | 1,900,320 | 147,456 | 147,456 |
| clustered | 50,000 | 407 | 506 | 247 | 9,862,416 | 589,824 | 589,824 |
| boundary | 1,000 | 285 | 295 | 155 | 178,008 | 192 | 192 |
| boundary | 10,000 | 484 | 481 | 258 | 1,777,920 | 576 | 576 |
| boundary | 50,000 | 423 | 592 | 306 | 8,762,784 | 2,304 | 2,304 |

Largest resident index allocation was 9,862,416 bytes at 50,000 clustered points. Its largest query scratch was 589,824 bytes for both algorithms. The conservative SDK index charge at 50,000 points was 25,601,024 bytes. Allocation metadata, existing input records, and MCP transport buffers are outside that index charge.
