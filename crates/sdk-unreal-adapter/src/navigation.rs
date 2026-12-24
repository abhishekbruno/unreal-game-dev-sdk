//! Validation of native navigation captures. This module has no engine-side executor.
use sdk_core::spatial::{COORDINATE_LIMIT, Point};
use sdk_core::{SdkError, SdkResult};
use serde::{Deserialize, Serialize};

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Request {
    pub version: u32,
    pub request_id: String,
    pub generation: u64,
    pub start_cm: Point,
    pub destination_cm: Point,
    pub tolerance_cm: u16,
    pub max_points: usize,
    pub allow_partial: bool,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Deserialize, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Status {
    Complete,
    Partial,
    Unreachable,
    BudgetExhausted,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct NativeCapture {
    pub request_id: String,
    pub generation: u64,
    pub status: Status,
    pub path_cm: Vec<Point>,
}

#[derive(Debug, Serialize)]
pub struct Observation {
    pub status: Status,
    pub point_count: usize,
}

pub fn validate(request: Request, capture: NativeCapture) -> SdkResult<Observation> {
    let invalid = |reason| SdkError::Workflow(format!("navigation validation: {reason}"));
    let valid_point = |p: &Point| {
        p.iter()
            .all(|v| v.unsigned_abs() <= COORDINATE_LIMIT as u64)
    };
    if request.version != 1
        || request.request_id.is_empty()
        || request.request_id.len() > 64
        || !request
            .request_id
            .bytes()
            .all(|b| b.is_ascii_alphanumeric() || b == b'-')
        || request.generation > (1 << 53) - 1
        || request.tolerance_cm > 5000
        || !(1..=512).contains(&request.max_points)
        || !valid_point(&request.start_cm)
        || !valid_point(&request.destination_cm)
    {
        return Err(invalid("invalid request"));
    }
    if request.request_id != capture.request_id || request.generation != capture.generation {
        return Err(invalid("stale generation or unrelated request"));
    }
    if capture.path_cm.len() > request.max_points || !capture.path_cm.iter().all(valid_point) {
        return Err(invalid("invalid path dimensions or point count"));
    }
    let near = |a: Point, b: Point| {
        (0..3)
            .map(|axis| i128::from(a[axis] - b[axis]).pow(2))
            .sum::<i128>()
            <= i128::from(request.tolerance_cm).pow(2)
    };
    match capture.status {
        Status::Complete | Status::Partial => {
            let [first, .., last] = capture.path_cm.as_slice() else {
                // A same-location query may legitimately return a single point.
                return if capture.status == Status::Complete
                    && capture.path_cm.first().is_some_and(|p| {
                        near(*p, request.start_cm) && near(*p, request.destination_cm)
                    }) {
                    Ok(Observation {
                        status: capture.status,
                        point_count: 1,
                    })
                } else {
                    Err(invalid("missing path"))
                };
            };
            if !near(*first, request.start_cm)
                || (capture.status == Status::Complete && !near(*last, request.destination_cm))
                || (capture.status == Status::Partial && !request.allow_partial)
            {
                return Err(invalid("path status or endpoint fails request policy"));
            }
        }
        _ if !capture.path_cm.is_empty() => {
            return Err(invalid("failure capture carries path points"));
        }
        _ => {}
    }
    Ok(Observation {
        status: capture.status,
        point_count: capture.path_cm.len(),
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn validates_complete_and_rejects_stale_or_partial() {
        let req = || Request {
            version: 1,
            request_id: "fixture".into(),
            generation: 7,
            start_cm: [0; 3],
            destination_cm: [10; 3],
            tolerance_cm: 1,
            max_points: 2,
            allow_partial: false,
        };
        let capture = |generation, status, end| NativeCapture {
            request_id: "fixture".into(),
            generation,
            status,
            path_cm: vec![[0; 3], end],
        };
        assert!(validate(req(), capture(7, Status::Complete, [10; 3])).is_ok());
        assert!(validate(req(), capture(6, Status::Complete, [10; 3])).is_err());
        assert!(validate(req(), capture(7, Status::Complete, [8; 3])).is_err());
        assert!(validate(req(), capture(7, Status::Partial, [8; 3])).is_err());
    }
}
