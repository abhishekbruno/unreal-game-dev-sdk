//! Structural connectivity, load-path tracing and single-point-of-failure
//! analysis for collapse and destruction planning.
//!
//! The model is a node/member graph in Unreal convention (right-handed, Z up,
//! metres, kilograms, newtons). Supported nodes are anchors, foundations or
//! ground contacts. External loads are force vectors; every node also carries
//! self-weight `mass * gravity` acting down (-Z).
//!
//! Load tracing is a deterministic support-tracing heuristic in the spirit of
//! real-time destruction systems (each node passes its downward demand to
//! neighbours strictly closer to a support, split evenly). It estimates *which
//! members carry load and how much*, not exact internal forces: lateral load
//! transfer, bending and moment frames are out of scope and remain native
//! solver/editor concerns. Redundancy is the maximum number of edge-disjoint
//! load paths from loaded nodes to supports (unit-capacity max-flow), and
//! single points of failure are graph bridges/articulation nodes.

use crate::{invalid, require_finite, require_range};
use sdk_core::SdkResult;
use sdk_security::sha256_hex;
use serde::{Deserialize, Serialize};

pub const MAX_STRUCTURE_NODES: usize = 512;
pub const MAX_STRUCTURE_MEMBERS: usize = 2048;

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct StructureNode {
    /// World position in metres, `[x, y, z]`, Z up.
    pub position: [f64; 3],
    /// Mass in kilograms (>= 0).
    pub mass_kg: f64,
    /// True when the node is anchored/foundation/grounded.
    pub supported: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct StructureMember {
    /// Index of the first node.
    pub a: usize,
    /// Index of the second node (must differ from `a`).
    pub b: usize,
    /// Cross-section area in square metres (> 0).
    pub area_m2: f64,
    /// Optional built-in material name (e.g. `"concrete"`, `"steel"`); used to
    /// derive a compression capacity for utilization estimates.
    #[serde(default)]
    pub material: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct StructureLoad {
    /// Node the load acts on.
    pub node: usize,
    /// Force vector in newtons, `[fx, fy, fz]`. Downward (-Z) forces increase
    /// demand; upward forces reduce it.
    pub force_n: [f64; 3],
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct StructureRequest {
    pub nodes: Vec<StructureNode>,
    #[serde(default)]
    pub members: Vec<StructureMember>,
    #[serde(default)]
    pub loads: Vec<StructureLoad>,
    /// Gravity in m/s^2, defaults to 9.81.
    #[serde(default = "crate::default_gravity")]
    pub gravity_mps2: f64,
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct MemberFlow {
    pub index: usize,
    pub a: usize,
    pub b: usize,
    /// Estimated scalar axial load carried, in newtons.
    pub axial_force_n: f64,
    /// Compression capacity `compressive_strength * area` when the member
    /// material matches the built-in table, otherwise `null`.
    pub capacity_n: Option<f64>,
    /// `axial_force_n / capacity_n` when capacity is known.
    pub utilization: Option<f64>,
    pub carries_load: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct NodeStatus {
    pub index: usize,
    pub supported: bool,
    /// True when a path of members reaches a supported node.
    pub reachable_to_support: bool,
    /// Downward demand in newtons (self-weight plus downward external load).
    pub demand_n: f64,
    /// Demand that could not be traced to a support (unresolved).
    pub residual_n: f64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct StructureReport {
    pub node_count: usize,
    pub member_count: usize,
    pub component_count: usize,
    pub component_sizes: Vec<usize>,
    /// Components containing no supported node: these fall as rigid bodies.
    pub unsupported_components: Vec<usize>,
    pub unsupported_node_count: usize,
    pub unsupported_mass_kg: f64,
    pub total_demand_n: f64,
    pub routed_load_n: f64,
    pub unresolved_load_n: f64,
    /// True when every loaded node can trace its demand to a support.
    pub stable_under_gravity: bool,
    /// Maximum number of edge-disjoint load paths (loaded nodes -> supports).
    pub load_path_redundancy: f64,
    /// Members whose removal disconnects the graph (single points of failure).
    pub bridge_members: Vec<usize>,
    /// Nodes whose removal disconnects the graph.
    pub articulation_nodes: Vec<usize>,
    pub member_flows: Vec<MemberFlow>,
    pub max_member_force_n: f64,
    pub nodes: Vec<NodeStatus>,
    pub fingerprint_sha256: String,
}

fn capacity_from_material(material: &Option<String>, area_m2: f64) -> Option<f64> {
    let name = material.as_deref()?.trim().to_ascii_lowercase();
    let profile = crate::material::builtin_material_table()
        .into_iter()
        .find(|m| m.name.eq_ignore_ascii_case(&name))?;
    Some(profile.compressive_strength_pa * area_m2)
}

pub fn analyze_structure(request: &StructureRequest) -> SdkResult<StructureReport> {
    let n = request.nodes.len();
    if !(2..=MAX_STRUCTURE_NODES).contains(&n) {
        return Err(invalid(&format!(
            "node count must be within [2, {MAX_STRUCTURE_NODES}], got {n}"
        )));
    }
    if request.members.len() > MAX_STRUCTURE_MEMBERS {
        return Err(invalid(&format!(
            "member count must be <= {MAX_STRUCTURE_MEMBERS}, got {}",
            request.members.len()
        )));
    }
    require_range("gravity_mps2", request.gravity_mps2, 0.01, 100.0)?;
    for (i, node) in request.nodes.iter().enumerate() {
        for (axis, &value) in node.position.iter().enumerate() {
            require_finite(&format!("nodes[{i}].position[{axis}]"), value)?;
        }
        require_range(&format!("nodes[{i}].mass_kg"), node.mass_kg, 0.0, 1.0e6)?;
    }
    for (i, m) in request.members.iter().enumerate() {
        if m.a >= n || m.b >= n {
            return Err(invalid(&format!("members[{i}] references a missing node")));
        }
        if m.a == m.b {
            return Err(invalid(&format!("members[{i}] is a self-loop")));
        }
        require_range(&format!("members[{i}].area_m2"), m.area_m2, 1.0e-6, 10.0)?;
    }
    for (i, load) in request.loads.iter().enumerate() {
        if load.node >= n {
            return Err(invalid(&format!("loads[{i}] references a missing node")));
        }
        for (axis, &value) in load.force_n.iter().enumerate() {
            require_finite(&format!("loads[{i}].force_n[{axis}]"), value)?;
        }
    }

    // --- connected components (union-find) ---
    let mut parent: Vec<usize> = (0..n).collect();
    fn find(parent: &mut [usize], x: usize) -> usize {
        let mut root = x;
        while parent[root] != root {
            root = parent[root];
        }
        let mut cur = x;
        while parent[cur] != cur {
            let next = parent[cur];
            parent[cur] = root;
            cur = next;
        }
        root
    }
    for m in &request.members {
        let ra = find(&mut parent, m.a);
        let rb = find(&mut parent, m.b);
        if ra != rb {
            parent[ra] = rb;
        }
    }
    let mut component_sizes: Vec<usize> = vec![0; n];
    for i in 0..n {
        component_sizes[find(&mut parent, i)] += 1;
    }
    let component_count = component_sizes.iter().filter(|s| **s > 0).count();
    let mut component_of: Vec<usize> = vec![0; n];
    {
        // stable component ids by smallest member index order for determinism
        let mut roots: Vec<usize> = (0..n).map(|i| find(&mut parent, i)).collect();
        roots.sort_unstable();
        roots.dedup();
        let mut id_of_root = std::collections::HashMap::new();
        for (id, root) in roots.iter().enumerate() {
            id_of_root.insert(*root, id);
        }
        for i in 0..n {
            component_of[i] = id_of_root[&find(&mut parent, i)];
        }
    }

    // --- adjacency ---
    let mut adj: Vec<Vec<(usize, usize)>> = vec![Vec::new(); n];
    for (eid, m) in request.members.iter().enumerate() {
        adj[m.a].push((m.b, eid));
        adj[m.b].push((m.a, eid));
    }

    // --- multi-source BFS from supported nodes ---
    const UNREACHABLE: usize = usize::MAX;
    let mut dist = vec![UNREACHABLE; n];
    let mut queue: Vec<usize> = Vec::new();
    for (i, node) in request.nodes.iter().enumerate() {
        if node.supported {
            dist[i] = 0;
            queue.push(i);
        }
    }
    let mut head = 0usize;
    while head < queue.len() {
        let u = queue[head];
        head += 1;
        for &(v, _) in &adj[u] {
            if dist[v] == UNREACHABLE {
                dist[v] = dist[u] + 1;
                queue.push(v);
            }
        }
    }

    // --- external demand per node ---
    let mut demand = vec![0.0f64; n];
    let mut loaded_nodes: Vec<usize> = Vec::new();
    for (i, node) in request.nodes.iter().enumerate() {
        demand[i] += node.mass_kg * request.gravity_mps2;
    }
    for load in &request.loads {
        // downward external force adds demand; upward reduces it
        demand[load.node] += -load.force_n[2];
    }
    for (i, d) in demand.iter().enumerate() {
        if *d > 0.0 && !loaded_nodes.contains(&i) {
            loaded_nodes.push(i);
        }
    }
    loaded_nodes.sort_unstable();

    // --- support-tracing load flow (farthest-from-support first) ---
    let mut inflow = vec![0.0f64; n];
    let mut member_flow = vec![0.0f64; request.members.len()];
    let mut order: Vec<usize> = (0..n).filter(|i| dist[*i] != UNREACHABLE).collect();
    order.sort_by(|&a, &b| dist[b].cmp(&dist[a]).then(a.cmp(&b)));
    let mut residual = vec![0.0f64; n];
    for &u in &order {
        if request.nodes[u].supported {
            // supports absorb everything routed to them
            continue;
        }
        let total = demand[u] + inflow[u];
        if total <= 0.0 {
            continue;
        }
        let mut lower: Vec<usize> = Vec::new();
        for &(v, _) in &adj[u] {
            if dist[v] != UNREACHABLE && dist[v] < dist[u] {
                lower.push(v);
            }
        }
        if lower.is_empty() {
            residual[u] = total;
            continue;
        }
        let share = total / lower.len() as f64;
        for &v in &lower {
            inflow[v] += share;
            if let Some(&(_, eid)) = adj[u].iter().find(|&&(nv, _)| nv == v) {
                member_flow[eid] += share;
            }
        }
    }
    // fragments with no path to any support carry their whole demand as residual
    for (i, node) in request.nodes.iter().enumerate() {
        if dist[i] == UNREACHABLE && !node.supported && demand[i] > 0.0 {
            residual[i] = demand[i];
        }
    }

    let total_demand: f64 = demand.iter().sum();
    // routed load = demand absorbed by supports (total demand minus residual)
    let unresolved: f64 = residual.iter().sum();
    let routed_load = (total_demand - unresolved).max(0.0);

    // component id -> node count (ids assigned by sorted root order above)
    let mut component_node_counts = vec![0usize; component_count];
    for i in 0..n {
        component_node_counts[component_of[i]] += 1;
    }
    let mut component_sizes = component_node_counts.clone();
    component_sizes.sort_unstable();
    component_sizes.reverse();

    let unsupported_components: Vec<usize> = (0..component_count)
        .filter(|c| !(0..n).any(|i| component_of[i] == *c && request.nodes[i].supported))
        .collect();
    let unsupported_node_count = unsupported_components
        .iter()
        .map(|c| component_node_counts.get(*c).copied().unwrap_or(0))
        .sum();
    let unsupported_mass: f64 = (0..n)
        .filter(|i| {
            let cid = component_of[*i];
            unsupported_components.contains(&cid)
        })
        .map(|i| request.nodes[i].mass_kg)
        .sum();

    // --- bridges and articulation nodes (iterative Tarjan) ---
    let (bridge_members, articulation_nodes) = tarjan_bridges(n, &adj);

    // --- redundancy: edge-disjoint load paths via unit-capacity max-flow ---
    let redundancy = compute_redundancy(n, request, &loaded_nodes);

    let member_flows: Vec<MemberFlow> = request
        .members
        .iter()
        .enumerate()
        .map(|(i, m)| {
            let force = member_flow[i];
            let capacity = capacity_from_material(&m.material, m.area_m2);
            let utilization = capacity.map(|c| if c > 0.0 { force / c } else { 0.0 });
            MemberFlow {
                index: i,
                a: m.a,
                b: m.b,
                axial_force_n: round6(force),
                capacity_n: capacity.map(round6),
                utilization: utilization.map(round6),
                carries_load: force > 1.0e-9,
            }
        })
        .collect();
    let max_member_force = member_flows
        .iter()
        .map(|f| f.axial_force_n.abs())
        .fold(0.0f64, f64::max);

    let nodes: Vec<NodeStatus> = (0..n)
        .map(|i| NodeStatus {
            index: i,
            supported: request.nodes[i].supported,
            reachable_to_support: dist[i] != UNREACHABLE,
            demand_n: round6(demand[i]),
            residual_n: round6(residual[i]),
        })
        .collect();

    let stable_under_gravity = unresolved <= 1.0e-6 && unsupported_components.is_empty();

    let mut fingerprint_input = format!(
        "n={n};m={};demand={};unresolved={};redundancy={redundancy};bridges={bridge_members:?};aps={articulation_nodes:?};",
        request.members.len(),
        round6(total_demand),
        round6(unresolved),
    );
    for f in &member_flows {
        fingerprint_input.push_str(&format!(
            "{}:{}:{}:{:.6};",
            f.index, f.a, f.b, f.axial_force_n
        ));
    }
    let fingerprint = sha256_hex(fingerprint_input.as_bytes());

    Ok(StructureReport {
        node_count: n,
        member_count: request.members.len(),
        component_count,
        component_sizes,
        unsupported_components,
        unsupported_node_count,
        unsupported_mass_kg: round6(unsupported_mass),
        total_demand_n: round6(total_demand),
        routed_load_n: round6(routed_load),
        unresolved_load_n: round6(unresolved),
        stable_under_gravity,
        load_path_redundancy: redundancy,
        bridge_members,
        articulation_nodes,
        max_member_force_n: round6(max_member_force),
        member_flows,
        nodes,
        fingerprint_sha256: fingerprint,
    })
}

fn round6(v: f64) -> f64 {
    (v * 1.0e6).round() / 1.0e6
}

fn tarjan_bridges(n: usize, adj: &[Vec<(usize, usize)>]) -> (Vec<usize>, Vec<usize>) {
    let mut disc = vec![usize::MAX; n];
    let mut low = vec![0usize; n];
    let mut timer = 0usize;
    let mut bridges: Vec<usize> = Vec::new();
    let mut articulations = vec![false; n];
    // stack frames: (node, parent_edge, next_neighbor_index)
    let mut stack: Vec<(usize, usize, usize)> = Vec::new();
    for root in 0..n {
        if disc[root] != usize::MAX {
            continue;
        }
        disc[root] = timer;
        low[root] = timer;
        timer += 1;
        let mut root_children = 0usize;
        stack.push((root, usize::MAX, 0));
        while let Some(&(node, pedge, idx)) = stack.last() {
            if idx < adj[node].len() {
                let (next, eid) = adj[node][idx];
                let last = stack.len() - 1;
                stack[last].2 += 1;
                if eid == pedge {
                    continue;
                }
                if disc[next] != usize::MAX {
                    low[node] = low[node].min(disc[next]);
                } else {
                    disc[next] = timer;
                    low[next] = timer;
                    timer += 1;
                    if node == root {
                        root_children += 1;
                    }
                    stack.push((next, eid, 0));
                }
            } else {
                let (node, pedge, _) = stack.pop().expect("stack frame");
                if let Some(&(parent, _, _)) = stack.last() {
                    low[parent] = low[parent].min(low[node]);
                    // `pedge` is the edge used to enter `node` from `parent`
                    if pedge != usize::MAX && low[node] > disc[parent] {
                        bridges.push(pedge);
                    }
                    if low[node] >= disc[parent] && parent != root {
                        articulations[parent] = true;
                    }
                }
            }
        }
        if root_children > 1 {
            articulations[root] = true;
        }
    }
    bridges.sort_unstable();
    let articulations: Vec<usize> = (0..n).filter(|i| articulations[*i]).collect();
    (bridges, articulations)
}

fn compute_redundancy(n: usize, request: &StructureRequest, loaded_nodes: &[usize]) -> f64 {
    if loaded_nodes.is_empty() {
        return 0.0;
    }
    let supports: Vec<usize> = (0..n).filter(|i| request.nodes[*i].supported).collect();
    if supports.is_empty() {
        return 0.0;
    }
    let source = n;
    let sink = n + 1;
    let mut dinic = Dinic::new(n + 2);
    // terminals are uncapacitated: redundancy counts member-disjoint paths.
    // loaded nodes that are already supports need no structural path.
    const INF: f64 = 1.0e9;
    for &i in loaded_nodes {
        if !request.nodes[i].supported {
            dinic.add_edge(source, i, INF, 0.0);
        }
    }
    for &s in &supports {
        dinic.add_edge(s, sink, INF, 0.0);
    }
    for m in &request.members {
        // undirected unit-capacity edge
        dinic.add_edge(m.a, m.b, 1.0, 1.0);
    }
    dinic.max_flow(source, sink)
}

struct Dinic {
    n: usize,
    graph: Vec<Vec<usize>>,
    to: Vec<usize>,
    cap: Vec<f64>,
}

impl Dinic {
    fn new(n: usize) -> Self {
        Dinic {
            n,
            graph: vec![Vec::new(); n],
            to: Vec::new(),
            cap: Vec::new(),
        }
    }

    fn add_edge(&mut self, u: usize, v: usize, c1: f64, c2: f64) {
        self.graph[u].push(self.to.len());
        self.to.push(v);
        self.cap.push(c1);
        self.graph[v].push(self.to.len());
        self.to.push(u);
        self.cap.push(c2);
    }

    fn max_flow(&mut self, s: usize, t: usize) -> f64 {
        let mut flow = 0.0;
        let mut level = vec![-1i64; self.n];
        loop {
            // BFS levels
            level.fill(-1);
            level[s] = 0;
            let mut queue = vec![s];
            let mut head = 0usize;
            while head < queue.len() {
                let u = queue[head];
                head += 1;
                for &eid in &self.graph[u] {
                    if self.cap[eid] > 1.0e-12 && level[self.to[eid]] < 0 {
                        level[self.to[eid]] = level[u] + 1;
                        queue.push(self.to[eid]);
                    }
                }
            }
            if level[t] < 0 {
                break;
            }
            let mut it = vec![0usize; self.n];
            loop {
                match self.dfs(s, t, f64::INFINITY, &mut level, &mut it) {
                    Some(f) if f > 1.0e-12 => flow += f,
                    _ => break,
                }
            }
        }
        flow
    }

    fn dfs(
        &mut self,
        v: usize,
        t: usize,
        f: f64,
        level: &mut Vec<i64>,
        it: &mut Vec<usize>,
    ) -> Option<f64> {
        if v == t {
            return Some(f);
        }
        while it[v] < self.graph[v].len() {
            let eid = self.graph[v][it[v]];
            let u = self.to[eid];
            if self.cap[eid] > 1.0e-12
                && level[u] == level[v] + 1
                && let Some(d) = self.dfs(u, t, f.min(self.cap[eid]), level, it)
            {
                self.cap[eid] -= d;
                self.cap[eid ^ 1] += d;
                return Some(d);
            }
            it[v] += 1;
        }
        None
    }
}
