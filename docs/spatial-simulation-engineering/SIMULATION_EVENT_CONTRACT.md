# Typed simulation event contract

V1 envelopes include world UUID, tick, phase, source system, source sequence and a tagged payload. `simulation_route_events` accepts one bounded batch and explicit tick watermarks. Fields use integers with unit names. Payloads cover rainfall, temperature, wetness, friction, terrain change, damage, destruction, chunk lifecycle and zone activation.

Identity is the world, tick, source and sequence. Duplicate pending identities and arrivals at closed ticks are errors. Delivery order is tick, phase, source, sequence. Route by event kind, sorting subscribers by ID. Queue caps cover event count and a logical byte charge that includes routed subscriber labels. Backpressure rejects the new event before insertion. A stateless failed MCP request publishes no partial result. Local consumers may record delivered events for replay and keep their own transactionally managed offsets.

The synthetic fixture records rainfall → wetness → friction → state delta → checkpoint replay. Rules in that fixture are integers for offline verification. The event queue defines transport and payload validation, while subscriber systems own simulation effects.
