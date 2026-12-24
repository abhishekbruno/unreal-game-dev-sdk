//! Philox4x32-10 from Salmon et al., SC11. For reproducible simulation.
use crate::replay::{CounterAddress, CounterRandom};

pub const ALGORITHM: &str = "philox4x32-10/address-v1";

pub struct Philox4x32;

impl CounterRandom for Philox4x32 {
    fn generate(&self, address: CounterAddress) -> [u32; 4] {
        let mut words = address.counter;
        let mut key = address.key;
        for _ in 0..10 {
            let left = u64::from(words[0]) * 0xd251_1f53;
            let right = u64::from(words[2]) * 0xcd9e_8d57;
            words = [
                (right >> 32) as u32 ^ words[1] ^ key[0],
                right as u32,
                (left >> 32) as u32 ^ words[3] ^ key[1],
                left as u32,
            ];
            key[0] = key[0].wrapping_add(0x9e37_79b9);
            key[1] = key[1].wrapping_add(0xbb67_ae85);
        }
        words
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::replay::counter_address;
    use uuid::Uuid;

    #[test]
    fn published_known_answers() {
        for (counter, key, expected) in [
            (
                [0; 4],
                [0; 2],
                [0x6627e8d5, 0xe169c58d, 0xbc57ac4c, 0x9b00dbd8],
            ),
            (
                [u32::MAX; 4],
                [u32::MAX; 2],
                [0x408f276d, 0x41c83b0e, 0xa20bc7c6, 0x6d5451fd],
            ),
            (
                [0x243f6a88, 0x85a308d3, 0x13198a2e, 0x03707344],
                [0xa4093822, 0x299f31d0],
                [0xd16cfe09, 0x94fdcceb, 0x5001e420, 0x24126ea1],
            ),
        ] {
            assert_eq!(
                Philox4x32.generate(CounterAddress { counter, key }),
                expected
            );
        }
    }

    #[test]
    fn independent_requests_survive_parallel_reordering_and_validate_tick() {
        let sample = |id| {
            Philox4x32.generate(
                counter_address(
                    1,
                    Uuid::from_u128(1),
                    Uuid::from_u128(2),
                    Uuid::from_u128(id),
                    100,
                    u64::MAX,
                )
                .unwrap(),
            )
        };
        let a = sample(3);
        let b = sample(4);
        assert_ne!(a, b);
        std::thread::scope(|scope| {
            let x = scope.spawn(|| sample(4));
            let y = scope.spawn(|| sample(3));
            assert_eq!(x.join().unwrap(), b);
            assert_eq!(y.join().unwrap(), a);
        });
        assert!(
            counter_address(
                1,
                Uuid::from_u128(1),
                Uuid::from_u128(2),
                Uuid::from_u128(3),
                crate::world_state::MAX_REVISION + 1,
                0
            )
            .is_err()
        );
    }
}
