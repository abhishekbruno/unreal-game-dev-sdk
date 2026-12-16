use sdk_core::{
    CapabilityPriority, CapabilityStatus, CapabilityV2, SdkError, SdkResult, SkillRecord, StudioId,
    is_valid_identifier,
};
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, HashSet};
use std::path::Path;

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CapabilitySummary {
    pub total: usize,
    pub by_status: BTreeMap<String, usize>,
    pub by_studio: BTreeMap<String, usize>,
    pub by_priority: BTreeMap<String, usize>,
}

#[derive(Debug, Clone)]
pub struct CapabilityRegistry {
    capabilities: Vec<CapabilityV2>,
    skills: Vec<SkillRecord>,
}

impl CapabilityRegistry {
    pub fn load_from_root(sdk_root: &Path) -> SdkResult<Self> {
        let v2_path = sdk_root.join("registry").join("capabilities-v2.json");
        let skills_path = sdk_root.join("registry").join("skills-v2.json");
        let capabilities: Vec<CapabilityV2> = if v2_path.is_file() {
            let raw = std::fs::read_to_string(&v2_path)?;
            serde_json::from_str(&raw)?
        } else {
            return Err(SdkError::Registry(format!(
                "missing V2 capability registry: {}",
                v2_path.display()
            )));
        };

        let skills: Vec<SkillRecord> = if skills_path.is_file() {
            let raw = std::fs::read_to_string(&skills_path)?;
            serde_json::from_str(&raw)?
        } else {
            Vec::new()
        };

        let reg = Self {
            capabilities,
            skills,
        };
        reg.validate()?;
        Ok(reg)
    }

    pub fn validate(&self) -> SdkResult<()> {
        let mut seen_ids = HashSet::new();
        for cap in &self.capabilities {
            if !is_valid_identifier(&cap.id) {
                return Err(SdkError::InvalidIdentifier(cap.id.clone()));
            }
            if !seen_ids.insert(cap.id.as_str()) {
                return Err(SdkError::Registry(format!(
                    "duplicate capability id: {}",
                    cap.id
                )));
            }
            if cap.status == CapabilityStatus::LiveVerified && cap.test_evidence.is_empty() {
                return Err(SdkError::Registry(format!(
                    "LIVE_VERIFIED capability '{}' lacks test_evidence",
                    cap.id
                )));
            }
        }
        Ok(())
    }

    pub fn all(&self) -> &[CapabilityV2] {
        &self.capabilities
    }

    pub fn skills(&self) -> &[SkillRecord] {
        &self.skills
    }

    pub fn get(&self, id: &str) -> SdkResult<&CapabilityV2> {
        self.capabilities
            .iter()
            .find(|c| c.id == id)
            .ok_or_else(|| SdkError::CapabilityNotFound(id.to_string()))
    }

    pub fn filter(
        &self,
        studio: Option<StudioId>,
        status: Option<CapabilityStatus>,
        priority: Option<CapabilityPriority>,
        query: Option<&str>,
    ) -> Vec<&CapabilityV2> {
        let q = query.map(|s| s.to_ascii_lowercase());
        self.capabilities
            .iter()
            .filter(|c| studio.is_none_or(|s| c.studio == s))
            .filter(|c| status.is_none_or(|st| c.status == st))
            .filter(|c| priority.is_none_or(|pr| c.priority == pr))
            .filter(|c| match &q {
                None => true,
                Some(needle) => {
                    c.id.to_ascii_lowercase().contains(needle)
                        || c.description.to_ascii_lowercase().contains(needle)
                        || c.primary_skill.to_ascii_lowercase().contains(needle)
                        || c.specialist_skills
                            .iter()
                            .any(|sk| sk.to_ascii_lowercase().contains(needle))
                }
            })
            .collect()
    }

    pub fn summary(&self) -> CapabilitySummary {
        let mut by_status = BTreeMap::new();
        let mut by_studio = BTreeMap::new();
        let mut by_priority = BTreeMap::new();
        for cap in &self.capabilities {
            let st = format!("{:?}", cap.status);
            *by_status.entry(st).or_insert(0) += 1;
            *by_studio.entry(cap.studio.to_string()).or_insert(0) += 1;
            let pr = format!("{:?}", cap.priority);
            *by_priority.entry(pr).or_insert(0) += 1;
        }
        CapabilitySummary {
            total: self.capabilities.len(),
            by_status,
            by_studio,
            by_priority,
        }
    }
}
