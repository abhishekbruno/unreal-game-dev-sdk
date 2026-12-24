# Serial dependency reference scheduler

A task describes a stable ID, domain, dependencies, read/write resources, priority, environment and a maximum work allowance. The scheduler validates all identifiers, counts and dependencies before Kahn traversal. The highest priority ready task runs first, with ties broken by stable ID. Work is serial, so resource writes cannot overlap. No native task executes from the Rust scheduler.

Reserve the maximum allowance before invoking the local runner. Deferred, failed, cancelled or pending native prerequisites block dependents. An independent task can continue. Cooperative cancellation is checked before each task and after its result. Runners must meter their own actual work and stage effects while they run. Limits are 1,024 tasks, 8,192 dependency edges and 32 resource names per read or write list. MCP fixture requests additionally honor profile limits. Each result reports status, work units and task/domain identity. The current tool runs synthetic work and supports failure/cancellation injection.

Scheduling cost is O(E + V log V) after validating and indexing names, which itself uses ordered lookups. Future parallel waves must validate read/write hazards, preserve stable effect publication and include cancellation and memory-pressure evidence. [UE Tasks prerequisites](https://dev.epicgames.com/documentation/unreal-engine/tasks-systems-in-unreal-engine)

The existing SDK scoped timer reports observed elapsed time for tasks that ran. Timing is a diagnostic and has no effect on deterministic priority or work-unit admission.
