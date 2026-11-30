from typing import Any, Iterator

from .container import dict_get, format_list
from .reporting_model import DefectFinding, Severity

TIP_LABEL_NONE = "none"

MAX_LISTED_TIPS = 10

# Values that Auspice shows as no label (`isValueValid()` in Auspice `src/util/globals.js`), compared in lowercase
AUSPICE_INVALID_STRINGS = {"unknown", "?", "nan", "na", "n/a", "", "unassigned"}


def tip_label_findings(tree_json: dict[str, Any], dataset_path: str, tree_json_path: str) -> list[DefectFinding]:
  """Return findings for a default tip label (`meta.display_defaults.tip_label`) that the tree cannot show.

  Auspice shows the attribute of each tip as its label, without a fallback to the node name, and rejects a default
  that no node has. Nextclade then also writes the name of each query sequence into this attribute.
  """
  key = dict_get(tree_json, ["meta", "display_defaults", "tip_label"])
  if not isinstance(key, str) or key == TIP_LABEL_NONE:
    return []

  nodes = list(iter_nodes(tree_json["tree"]))
  if not any(has_attr(node, key) for node in nodes):
    return [
      DefectFinding(
        severity=Severity.WARNING,
        code="dataset.tip_label.missing_attr",
        title="Tip label attribute missing",
        problem=f"The default tip label is `{key}`, but no node of the tree has this attribute",
        impact="Auspice ignores this default, and the tree shows node names as tip labels. Nextclade removes the default",
        dataset_path=dataset_path,
        filepath=tree_json_path,
        json_path="meta.display_defaults.tip_label",
        recommended_action=f"Export `{key}` into the tree, for example with `metadata_columns` in the Auspice config of the workflow, or remove `tip_label`",
        source="dataset-integrity-check",
        details={"key": key},
      )
    ]

  tips = [node for node in nodes if not node.get("children")]
  unlabeled = [node.get("name", "?") for node in tips if not has_label(node, key)]
  if not unlabeled:
    return []

  examples = unlabeled[:MAX_LISTED_TIPS]
  others = len(unlabeled) - len(examples)
  listed = format_list(examples, quote="") + (f" and {others} more" if others else "")
  return [
    DefectFinding(
      severity=Severity.NOTICE,
      code="dataset.tip_label.tips_without_label",
      title="Tips without tip label",
      problem=f"Tips without `{key}` show no tip label in the default view: {listed} ({len(unlabeled)} of {len(tips)} tips)",
      impact="These tips have no label until the user selects another tip label",
      dataset_path=dataset_path,
      filepath=tree_json_path,
      recommended_action=f"Give these tips a value for `{key}` in the metadata of the workflow",
      source="dataset-integrity-check",
      details={
        "key": key,
        "tips_total": len(tips),
        "tips_without_label": len(unlabeled),
        "examples": examples,
      },
    )
  ]


def iter_nodes(root: dict[str, Any]) -> Iterator[dict[str, Any]]:
  """Iterate over all nodes of an Auspice tree in depth-first pre-order, without recursion"""
  stack = [root]
  while stack:
    node = stack.pop()
    yield node
    stack.extend(reversed(node.get("children", [])))


def has_attr(node: dict[str, Any], key: str) -> bool:
  """Return whether the node has the attribute, by the rule that Auspice uses to offer it as a tip label"""
  attr = node.get("node_attrs", {}).get(key)
  return isinstance(attr, dict) and "value" in attr


def has_label(node: dict[str, Any], key: str) -> bool:
  """Return whether Auspice shows a label for the node when the tip label is `key`"""
  if not has_attr(node, key):
    return False
  value = node["node_attrs"][key]["value"]
  if isinstance(value, str):
    return value.lower() not in AUSPICE_INVALID_STRINGS
  # Numbers and booleans (`bool` is a subclass of `int`)
  return isinstance(value, (int, float))
