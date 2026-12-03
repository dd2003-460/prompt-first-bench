"""P2 图 01 模块入口(薄壳): re-export schema/helpers/nodes + build_graph (接口冻结, 行为零变化)."""
from langgraph.graph import StateGraph
import re

from graph01_schema import *
from graph01_helpers import *
from graph01_nodes import *
from graph01_schema import S, MAX_REWORKS, ZERO_PROGRESS_LIMIT, llm
from graph01_helpers import (_is_gap_id, _parse_factors, _validate_factors, _write_artifact, _constraint_hits,
                             _parse_challenges, _looks_no_defect, _rewrite_targets, _DIM_SUFFIXES, _GENERIC_DIMS)

def build_graph(checkpointer=None):
    g = StateGraph(S)
    g.add_node("decompose", decompose)
    g.add_node("ortho-check", ortho_check)
    g.add_node("challenge", challenge)
    g.add_node("gate", gate)
    g.add_node("gap_retrieve", gap_retrieve)
    g.set_entry_point("decompose")
    g.add_edge("decompose","ortho-check")
    g.add_edge("ortho-check","challenge")
    g.add_edge("challenge","gate")
    g.add_conditional_edges("gate", route_after_gate, {"decompose":"decompose","gap_retrieve":"gap_retrieve",END:END})
    g.add_edge("gap_retrieve","decompose")
    return g.compile(checkpointer=checkpointer)

if __name__ == "__main__":
    build_graph(); print("graph01 OK")
