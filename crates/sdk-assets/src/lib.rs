pub mod character;
pub mod engineering_quality;
pub mod pipeline;
pub use character::*;
pub use pipeline::*;

use sdk_core::{SdkError, SdkResult};
use sdk_security::sha256_hex;
use serde::{Deserialize, Serialize};
use std::io::Write;
use std::path::Path;
use tempfile::NamedTempFile;

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct AssetPackageVerification {
    pub path: String,
    pub exists: bool,
    pub size_bytes: u64,
    pub sha256: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct GlbHeaderInfo {
    pub valid: bool,
    pub version: u32,
    pub declared_length: u32,
    pub actual_length: u64,
}

pub fn verify_disk_package(path: &Path) -> SdkResult<AssetPackageVerification> {
    if !path.is_file() {
        return Ok(AssetPackageVerification {
            path: path.display().to_string(),
            exists: false,
            size_bytes: 0,
            sha256: None,
        });
    }
    let bytes = std::fs::read(path)?;
    Ok(AssetPackageVerification {
        path: path.display().to_string(),
        exists: true,
        size_bytes: bytes.len() as u64,
        sha256: Some(sha256_hex(&bytes)),
    })
}

/// Validates a GLB binary container header (`glTF` magic 0x46546C67, version 2, exact byte length).
pub fn inspect_glb_header(path: &Path) -> SdkResult<GlbHeaderInfo> {
    let bytes = std::fs::read(path)?;
    if bytes.len() < 12 {
        return Err(SdkError::Workflow(format!(
            "GLB file too short ({} bytes): {}",
            bytes.len(),
            path.display()
        )));
    }
    let magic = u32::from_le_bytes(bytes[0..4].try_into().unwrap());
    let version = u32::from_le_bytes(bytes[4..8].try_into().unwrap());
    let declared_length = u32::from_le_bytes(bytes[8..12].try_into().unwrap());
    let actual_length = bytes.len() as u64;
    let valid = magic == 0x4654_6C67 && version == 2 && u64::from(declared_length) == actual_length;
    Ok(GlbHeaderInfo {
        valid,
        version,
        declared_length,
        actual_length,
    })
}

/// Atomically writes bytes to `target` using a temp file in the same directory.
pub fn atomic_write_bytes(target: &Path, data: &[u8]) -> SdkResult<()> {
    let parent = target
        .parent()
        .ok_or_else(|| SdkError::PathViolation("target has no parent directory".into()))?;
    std::fs::create_dir_all(parent)?;
    let mut temp = NamedTempFile::new_in(parent)?;
    temp.write_all(data)?;
    temp.flush()?;
    temp.persist(target).map_err(|e| SdkError::Io(e.error))?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn atomic_write_and_verify_package() {
        let dir = tempfile::tempdir().unwrap();
        let file = dir.path().join("sample.uasset");
        atomic_write_bytes(&file, b"unreal-package-bytes").unwrap();
        let info = verify_disk_package(&file).unwrap();
        assert!(info.exists);
        assert_eq!(info.size_bytes, 20);
        assert!(info.sha256.is_some());
    }
}
