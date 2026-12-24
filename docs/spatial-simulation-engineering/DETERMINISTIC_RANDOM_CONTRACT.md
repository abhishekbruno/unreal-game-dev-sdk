# Deterministic random streams

`simulation_random_sample` implements `philox4x32-10/address-v1`. Input names are `world`, `system`, `entity`, `seed`, `tick`, and `sample`. Use UUID strings and decimal u64 text for seed and sample. The tick uses the existing JSON-safe integer limit. The SDK address profile derives the key from SHA-256 over a fixed domain label, little-endian seed and UUID bytes. Tick and sample each occupy two little-endian counter words. The key consists of the first two little-endian digest words. Hold stable system and entity identities across workload reordering.

Philox runs ten rounds using widened unsigned multiplication, high and low word extraction, XOR and defined wrapping key increments. The output is four raw 32-bit words. Applications should select disjoint sample addresses per draw and define unbiased mapping separately. The 64-bit addressing key can collide for distinct scopes. These words are for simulation and carry no security guarantee.

Tests cover published vectors for zero, maximum and nontrivial inputs, parallel reorderings and invalid tick ranges. [Random123 vectors](https://github.com/DEShawResearch/random123/blob/9545ff6413f258be2f04c1d319d99aaef7521150/tests/kat_vectors) · [Algorithm paper](https://thesalmons.org/john/random123/papers/random123sc11.pdf)
