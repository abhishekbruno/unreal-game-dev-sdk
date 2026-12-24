//! Input-bounded workload decisions and a CPU reference for an offline compute fixture.
use sdk_core::{SdkError, SdkResult};
use serde::{Deserialize, Serialize};

fn invalid(message: &str) -> SdkError {
    SdkError::Workflow(message.into())
}

#[derive(Clone, Copy, Debug, Deserialize, Serialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum Pressure {
    Balanced,
    LowMemory,
    CpuConstrained,
    GpuConstrained,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Sample {
    pub timestamp_ms: u64,
    pub available_ram_mib: u32,
    pub cpu_percent: u8,
    pub vram_used_mib: u32,
    pub vram_budget_mib: u32,
    pub gpu_percent: u8,
}

#[derive(Debug, Serialize)]
pub struct Decision {
    pub timestamp_ms: u64,
    pub pressure: Pressure,
    pub workers: usize,
    pub simulation_hz: u8,
    pub batch_entities: u32,
    pub geometry_lod_bias: u8,
    pub texture_budget_mib: u32,
    pub resolution_percent: u8,
    pub streaming_batch_mib: u16,
    pub crowd_budget: u32,
    pub physics_substep_budget: u8,
    pub background_shader_budget: u8,
}

/// Evaluate chronological samples using hysteresis and a two-sample, two-second recovery margin.
/// Recommendations do not apply OS settings or change the running renderer.
pub fn pressure_policy(samples: &[Sample], worker_limit: usize) -> SdkResult<Vec<Decision>> {
    if samples.is_empty() || samples.len() > 512 || !(1..=8).contains(&worker_limit) {
        return Err(invalid("invalid hardware sample count or worker limit"));
    }
    let worker_limit =
        worker_limit.min(std::thread::available_parallelism().map_or(1, |n| n.get()));
    let mut last = None;
    let mut changed_at = 0;
    let mut healthy = 0;
    let mut state = Pressure::Balanced;
    let mut decisions = Vec::with_capacity(samples.len());
    for s in samples {
        if last.is_some_and(|previous| previous >= s.timestamp_ms)
            || s.cpu_percent > 100
            || s.gpu_percent > 100
            || s.vram_budget_mib == 0
        {
            return Err(invalid("invalid or out-of-order hardware sample"));
        }
        last = Some(s.timestamp_ms);
        let vram = u64::from(s.vram_used_mib) * 100 / u64::from(s.vram_budget_mib);
        let observed = if s.available_ram_mib < 1024 {
            Pressure::LowMemory
        } else if vram >= 90 || s.gpu_percent >= 95 {
            Pressure::GpuConstrained
        } else if s.cpu_percent >= 90 {
            Pressure::CpuConstrained
        } else {
            Pressure::Balanced
        };
        let healthy_sample =
            s.available_ram_mib >= 1536 && vram <= 80 && s.gpu_percent <= 85 && s.cpu_percent <= 75;
        healthy = if healthy_sample { healthy + 1 } else { 0 };
        if (observed != Pressure::Balanced
            && (state == Pressure::Balanced
                || (observed == Pressure::LowMemory && state != observed)
                || (state != Pressure::LowMemory
                    && state != observed
                    && s.timestamp_ms - changed_at >= 2000)))
            || (state != Pressure::Balanced && healthy >= 2 && s.timestamp_ms - changed_at >= 2000)
        {
            changed_at = s.timestamp_ms;
            state = observed;
        }
        let (
            workers,
            hz,
            batch,
            geometry_bias,
            texture_pct,
            resolution,
            stream,
            crowd,
            physics,
            shader,
        ) = match state {
            Pressure::Balanced => (worker_limit, 30, 4096, 0, 65, 100, 64, 2000, 4, 2),
            Pressure::LowMemory => (1, 15, 512, 2, 35, 75, 12, 400, 2, 0),
            Pressure::CpuConstrained => (worker_limit.min(2), 15, 1024, 1, 55, 100, 24, 600, 2, 0),
            Pressure::GpuConstrained => (worker_limit.min(4), 20, 2048, 1, 40, 70, 24, 1000, 3, 0),
        };
        decisions.push(Decision {
            timestamp_ms: s.timestamp_ms,
            pressure: state,
            workers,
            simulation_hz: hz,
            batch_entities: batch,
            geometry_lod_bias: geometry_bias,
            texture_budget_mib: (u64::from(s.vram_budget_mib) * texture_pct / 100).min(8192) as u32,
            resolution_percent: resolution,
            streaming_batch_mib: stream,
            crowd_budget: crowd,
            physics_substep_budget: physics,
            background_shader_budget: shader,
        });
    }
    Ok(decisions)
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct NoiseRequest {
    pub width: u32,
    pub height: u32,
    pub seed: u32,
    pub output_budget_bytes: usize,
}

#[derive(Debug, Serialize)]
pub struct NoiseResult {
    pub backend: &'static str,
    pub values: Vec<u32>,
}

pub fn noise_cpu(request: NoiseRequest) -> SdkResult<NoiseResult> {
    let count = u64::from(request.width) * u64::from(request.height);
    if count == 0 || count > 65_536 || count * 4 > request.output_budget_bytes as u64 {
        return Err(invalid(
            "compute dimensions exceed the bounded output budget",
        ));
    }
    let values = (0..count as u32)
        .map(|i| {
            let mut x = (i ^ request.seed).wrapping_mul(0x9e37_79b9);
            x ^= x >> 16;
            x = x.wrapping_mul(0x85eb_ca6b);
            (x ^ (x >> 13)) & 65535
        })
        .collect();
    Ok(NoiseResult {
        backend: "cpu",
        values,
    })
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Comparison {
    pub baseline_fixture: String,
    pub candidate_fixture: String,
    pub baseline: Vec<crate::PerformanceSample>,
    pub candidate: Vec<crate::PerformanceSample>,
    pub quality_review_accepted: bool,
}

#[derive(Debug, Serialize)]
pub struct ComparisonReport {
    pub baseline: crate::PerformanceAnalysis,
    pub candidate: crate::PerformanceAnalysis,
    pub baseline_p95_ms: f64,
    pub candidate_p95_ms: f64,
    pub recommendation: &'static str,
}

pub fn compare(input: Comparison) -> SdkResult<ComparisonReport> {
    if input.baseline_fixture.is_empty()
        || input.baseline_fixture.len() > 128
        || input.baseline_fixture != input.candidate_fixture
        || input.baseline.len() != input.candidate.len()
        || !(20..=2048).contains(&input.baseline.len())
    {
        return Err(invalid(
            "performance captures require a matching fixture and sample count",
        ));
    }
    let reference = &input.baseline[0];
    for samples in [&input.baseline, &input.candidate] {
        if samples
            .windows(2)
            .any(|pair| pair[0].timestamp_s >= pair[1].timestamp_s)
            || samples.iter().any(|s| {
                s.resolution != reference.resolution
                    || s.upscaler != reference.upscaler
                    || s.vram_budget_mb != reference.vram_budget_mb
                    || !s.timestamp_s.is_finite()
                    || s.vram_budget_mb == 0
                    || [
                        s.native_fps,
                        s.displayed_fps,
                        s.generated_fps,
                        s.gpu_frame_ms,
                        s.game_thread_ms,
                        s.render_thread_ms,
                    ]
                    .into_iter()
                    .any(|v| !v.is_finite() || !(0.0..=10000.0).contains(&v))
                    || s.native_fps < 0.01
            })
        {
            return Err(invalid(
                "performance samples differ in capture settings or contain invalid timings",
            ));
        }
    }
    let percentile = |samples: &[crate::PerformanceSample]| {
        let mut frames: Vec<_> = samples.iter().map(|s| 1000.0 / s.native_fps).collect();
        frames.sort_by(f64::total_cmp);
        frames[(frames.len() * 95).div_ceil(100) - 1]
    };
    let baseline_p95_ms = percentile(&input.baseline);
    let candidate_p95_ms = percentile(&input.candidate);
    let baseline = crate::analyze_performance_samples(&input.baseline)?;
    let candidate = crate::analyze_performance_samples(&input.candidate)?;
    let recommendation = if candidate_p95_ms > baseline_p95_ms * 1.02
        || candidate.peak_vram_used_mb > candidate.vram_budget_mb
    {
        "review_rollback"
    } else if !input.quality_review_accepted {
        "await_quality_review"
    } else if candidate_p95_ms < baseline_p95_ms * 0.98 {
        "propose_retention"
    } else {
        "inconclusive"
    };
    Ok(ComparisonReport {
        baseline,
        candidate,
        baseline_p95_ms,
        candidate_p95_ms,
        recommendation,
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn pressure_has_hysteresis_and_cpu_fallback_has_limits() {
        let sample = |timestamp_ms, cpu_percent| Sample {
            timestamp_ms,
            cpu_percent,
            available_ram_mib: 4096,
            vram_used_mib: 2000,
            vram_budget_mib: 4096,
            gpu_percent: 65,
        };
        let d = pressure_policy(
            &[
                sample(0, 95),
                sample(100, 70),
                sample(800, 70),
                sample(2500, 70),
            ],
            8,
        )
        .unwrap();
        assert_eq!(d[2].pressure, Pressure::CpuConstrained);
        assert_eq!(d[3].pressure, Pressure::Balanced);
        assert!(
            noise_cpu(NoiseRequest {
                width: 2,
                height: 2,
                seed: 0,
                output_budget_bytes: 15
            })
            .is_err()
        );
        assert_eq!(
            noise_cpu(NoiseRequest {
                width: 2,
                height: 2,
                seed: 0,
                output_budget_bytes: 16
            })
            .unwrap()
            .values[0],
            0
        );
    }
}
